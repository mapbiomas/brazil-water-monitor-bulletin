"""Liga cada feature_id da planilha de municípios do Monitor a um município do IBGE (código, nome certo, UF).
Nome com acento quebrado (�) vira curinga; nomes repetidos (ex.: "Bom Jesus") são resolvidos escolhendo a UF
que faz a soma dos municípios bater com a planilha de estados em todos os meses (cada código IBGE usado uma vez).
Uso: python3 casar_municipios.py stats_municipio_vX.csv stats_estado_vX.csv municipios_ibge.csv estados_ibge.csv tabela_ligacao.csv [stats_municipio_boletim.csv]
Lista do IBGE: github.com/kelvins/municipios-brasileiros (csv/municipios.csv e csv/estados.csv)."""
import sys, re, unicodedata, difflib, itertools
import numpy as np, pandas as pd

fm, fe, fib, fuf, fout = sys.argv[1:6]
M = pd.read_csv(fm, usecols=['feature_id','nome','ano','mes','ha_agua'])
E = pd.read_csv(fe)
ib = pd.read_csv(fib); ufs = pd.read_csv(fuf, encoding='utf-8-sig').set_index('codigo_uf')
ib['uf'] = ib.codigo_uf.map(ufs.uf); ib['nome_uf'] = ib.codigo_uf.map(ufs.nome)

norm = lambda s: re.sub(r"[-'’\s]+", ' ', unicodedata.normalize('NFKD', s).encode('ascii','ignore').decode()).lower().strip()
ib['k'] = ib.nome.map(norm)
# grafia "frouxa": z=s e letras dobradas simples (Santa Terezinha/Teresinha, Graccho/Gracho);
# nomes com parênteses valem pelos dois nomes ("Augusto Severo (Campo Grande)")
frouxo = lambda k: re.sub(r'([a-z])\1', r'\1', k.replace('z', 's'))
ib['kk'] = [{frouxo(norm(p)) for p in [n, re.sub(r'\s*\(.*\)', '', n)] + re.findall(r'\((.*?)\)', n)} for n in ib.nome]
# nomes que mudaram entre a base do Monitor e a lista do IBGE (chave = nome normalizado sem o caractere quebrado)
APELIDO = {'arez':'ares', 'ass':'acu', 'janurio cicco':'januario cicco (boa saude)',
           'taboco':'fortaleza do tabocao', 'so luiz do anau':'sao luiz'}
def candidatos(nome):
    n = nome.strip().strip('[]').strip()
    if 'rea Operacional' in n: return []   # Áreas Operacionais (lagoas do RS), tratadas à parte
    a = APELIDO.get(norm(n.replace('\ufffd', '')))
    if a: return ib.index[ib.k == a].tolist()
    rx = re.compile('^' + re.escape(frouxo(norm(n.replace('�', '#')))).replace('\\#', '#').replace('#', '.?') + '$')   # caractere quebrado = 1 letra (ou nenhuma, se era letra dobrada)
    c = ib.index[ib.kk.map(lambda ks: any(rx.match(k) for k in ks))].tolist()
    if not c:   # grafias diferentes (Arez/Arês, Biritiba Mirim/Biritiba-Mirim): o mais parecido
        alvo = norm(n.replace('�', ''))
        c = ib.index[ib.k.isin(difflib.get_close_matches(alvo, ib.k.tolist(), n=3, cutoff=0.8))].tolist()
    return c

ids = M[M.feature_id != 0].drop_duplicates('feature_id')[['feature_id','nome']].reset_index(drop=True)
ids['cand'] = ids.nome.map(candidatos)
lagoa = ids.nome.str.contains('rea Operacional')   # Áreas Operacionais (Lagoa dos Patos e Lagoa Mirim): RS, fora da lista de municípios
sem = ids[(ids.cand.map(len) == 0) & ~lagoa]
assert sem.empty, f'sem candidato: {sem.nome.tolist()}'

# séries (municípios x meses) e resíduo por estado
P = M[M.feature_id != 0].pivot_table(index='feature_id', columns=['ano','mes'], values='ha_agua', fill_value=0)
P = P.loc[ids.feature_id].to_numpy()
LAG = list(ids.index[lagoa])
E = E.copy(); E.loc[E.feature_id == 0, 'nome'] = 'Rio Grande do Sul'   # RS = "sem feição" na planilha de estados
fix = lambda s: next((u for u in ufs.nome if re.fullmatch('.'.join(re.escape(t) for t in s.split('�')), u)), s)
E['uf'] = E.nome.map(fix).map(dict(zip(ufs.nome, ufs.uf)))
assert E.uf.notna().all(), 'UF da planilha de estados sem correspondência'
Q = E.pivot_table(index='uf', columns=['ano','mes'], values='ha_agua', fill_value=0)

# atribuição: grupos de ids que disputam os mesmos códigos
asg = {}; usado = set()
for i, c in enumerate(ids.cand):
    if i in LAG: continue
    if len(c) == 1: asg[i] = c[0]; usado.add(c[0])
duplic = [c for c, n in pd.Series([x for i, x in asg.items()]).value_counts().items() if n > 1]
assert not duplic, f'código IBGE usado duas vezes: {duplic}'
amb = [i for i in range(len(ids)) if i not in asg and i not in LAG]
# chute inicial: emparelhamento válido (cada código IBGE uma vez) entre os ambíguos e os códigos ainda livres
from scipy.optimize import linear_sum_assignment
cods = sorted({c for i in amb for c in ids.cand[i] if c not in usado})
C = np.full((len(amb), len(cods)), 1e9); pos = {c: k for k, c in enumerate(cods)}
for r, i in enumerate(amb):
    for c in ids.cand[i]:
        if c in pos: C[r, pos[c]] = 0
lin, col = linear_sum_assignment(C)
assert C[lin, col].max() == 0, 'não há como dar um código IBGE diferente a cada município ambíguo'
for r, k in zip(lin, col): asg[amb[r]] = cods[k]
uf_de = lambda i: 'RS' if i in LAG else ib.uf[asg[i]]
# Otimização global (MILP): escolhe o código de cada ambíguo para que a soma por UF bata com a planilha de estados,
# minimizando o erro absoluto em todos os meses; cada código IBGE é usado no máximo uma vez.
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix
Ufs = list(Q.index); nm = Q.shape[1]
base = Q.to_numpy().astype(float).copy()
for i in range(len(ids)):
    if i not in amb: base[Ufs.index(uf_de(i))] -= P[i]
pares = [(i, c) for i in amb for c in ids.cand[i] if c not in usado]   # códigos dos não ambíguos já estão ocupados
nx, ne = len(pares), len(Ufs) * nm                     # variáveis: x (escolha) + e (erro absoluto por UF x mês)
A = lil_matrix((len(amb) + len(set(c for _, c in pares)) + 2 * ne, nx + ne)); lo, hi = [], []
r = 0
for i in amb:                                          # cada ambíguo recebe um código
    for k, (ii, c) in enumerate(pares):
        if ii == i: A[r, k] = 1
    lo.append(1); hi.append(1); r += 1
for c in sorted(set(c for _, c in pares)):             # cada código no máximo uma vez
    for k, (ii, cc) in enumerate(pares):
        if cc == c: A[r, k] = 1
    lo.append(0); hi.append(1); r += 1
for su, u in enumerate(Ufs):                           # e >= |base - soma(x*P)|
    for m in range(nm):
        ei = nx + su * nm + m
        for sgn in (1, -1):
            for k, (ii, c) in enumerate(pares):
                if ib.uf[c] == u and P[ii][m]: A[r, k] = sgn * P[ii][m]
            A[r, ei] = 1
            lo.append(sgn * base[su, m]); hi.append(np.inf); r += 1
obj = np.r_[np.zeros(nx), np.ones(ne)]
res = milp(obj, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=np.r_[np.ones(nx), np.zeros(ne)],
           bounds=Bounds(np.r_[np.zeros(nx), np.zeros(ne)], np.r_[np.ones(nx), np.full(ne, np.inf)]), options={'time_limit': 300})
assert res.x is not None, f'otimização sem solução: {res.message}'
for k, (i, c) in enumerate(pares):
    if res.x[k] > 0.5: asg[i] = c
E1 = res.x[nx:].reshape(len(Ufs), nm)
print('otimização:', res.message, '| erro absoluto médio por UF e mês (ha):', round(E1.mean()), '| maior:', round(E1.max()))
assert len(set(asg.values())) == len(asg), 'código IBGE repetido'
print('Áreas Operacionais (RS):', ids.nome[LAG].tolist())

out = ids[['feature_id']].copy()
out['codigo_ibge'] = [ib.codigo_ibge[asg[i]] if i in asg else '' for i in range(len(ids))]
out['nome'] = [ib.nome[asg[i]] if i in asg else ids.nome[i].replace('\ufffdrea', 'Área') for i in range(len(ids))]
out['uf'] = [uf_de(i) for i in range(len(ids))]
out['ambiguo'] = [len(c) > 1 for c in ids.cand]
out.to_csv(fout, index=False)
print(f'{len(out)} municípios | {out.ambiguo.sum()} resolvidos pela soma dos estados | {out.codigo_ibge.replace('', pd.NA).nunique()} códigos distintos')

# planilha enxuta para o boletim: nome correto + UF, sem as Áreas Operacionais (lagoas, não são municípios)
if len(sys.argv) > 6:
    s = M[M.feature_id.isin(out.feature_id[out.codigo_ibge != ''])].merge(out[['feature_id','codigo_ibge','nome','uf']], on='feature_id', suffixes=('_x', ''))
    s = s.assign(feature_id=s.codigo_ibge, ha_agua=s.ha_agua.round(1))[['feature_id','nome','uf','ano','mes','ha_agua']]
    s.to_csv(sys.argv[6], index=False)
    print(f'{sys.argv[6]}: {len(s)} linhas, {s.feature_id.nunique()} municípios')

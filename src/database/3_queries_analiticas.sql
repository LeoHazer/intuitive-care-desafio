-- 1. Listar as 10 operadoras que tiveram maiores despesas no último ano?
SELECT 
    o.reg_ans, 
    o.razao_social, 
    SUM(d.valor) as total_despesas
FROM demonstracoes_contabeis d
JOIN operadoras o ON d.reg_ans = o.reg_ans
WHERE d.ano = (SELECT MAX(ano) FROM demonstracoes_contabeis)
GROUP BY o.reg_ans, o.razao_social
ORDER BY total_despesas DESC
LIMIT 10;

-- 2. Qual a soma total de despesas por Trimestre/Ano?
SELECT 
    ano,
    trimestre,
    SUM(valor) as total_geral
FROM demonstracoes_contabeis
GROUP BY ano, trimestre
ORDER BY ano DESC, trimestre DESC;

-- 3. Busca específica usando o Índice criado

EXPLAIN SELECT * FROM demonstracoes_contabeis 
WHERE descricao LIKE 'EVENTOS%';
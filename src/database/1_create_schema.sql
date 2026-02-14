
CREATE DATABASE IF NOT EXISTS intuitive_care_teste;
USE intuitive_care_teste;

-- Tabela de Operadoras
CREATE TABLE IF NOT EXISTS operadoras (
    reg_ans VARCHAR(20) PRIMARY KEY,
    cnpj VARCHAR(20),
    razao_social VARCHAR(255),
    uf VARCHAR(2),
    modalidade VARCHAR(100)
);

-- Tabela de Despesas 
CREATE TABLE IF NOT EXISTS demonstracoes_contabeis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reg_ans VARCHAR(20),
    ano INT,
    trimestre VARCHAR(10), -- Caso exista
    cd_conta VARCHAR(50),
    descricao VARCHAR(255),
    valor DECIMAL(15,2),
    data_carga TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
   
    FOREIGN KEY (reg_ans) REFERENCES operadoras(reg_ans)
);

-- Índices para otimizar as buscas pedidas no teste
CREATE INDEX idx_operadora_ano ON demonstracoes_contabeis(reg_ans, ano);
CREATE INDEX idx_descricao ON demonstracoes_contabeis(descricao);

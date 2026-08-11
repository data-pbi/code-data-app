# Dúvidas para o usuário — Lutiner (análise de fórmulas)

> Regra do pipeline: nenhuma ambiguidade foi resolvida por conta própria. Responda cada item
> preenchendo a linha `RESPOSTA:` antes de autorizar o `modelador-dados`. Itens 1-8 são
> estruturais (bloqueiam a modelagem); os demais afinam o resultado.

---

## Terminologia e dimensões (estrutural)

1. [TERMINOLOGIA — Grupo] O briefing define "Grupo = grupo de produtos / Business Unit". Mas nas
   planilhas "Grupo" significa **consolidação Matriz + Filial** (aba "Resultado Grupo" = `Resultado Matriz + Resultado filial`; títulos "TOTAL DO GRUPO"). São conceitos diferentes. Confirmar: no dashboard, "Grupo" deve ser a **dimensão de consolidação (Total Matriz+Filial)** e NÃO uma dimensão de produto/BU?
   RESPOSTA: a Terminologia "GRUPO" usad no briefing se trata das "EQUIPES" nas planilhas. Pode trocar o termo para equipes que são as equipes Lutiner, Lanandele, Mirandele, etc. 

2. [TERMINOLOGIA — Equipe/BU] As 7 "Equipes" (Lutiner, Lanandele, Mirandele, Neduda, Neluse, Sadile, Canal Flex) são marcas/empresas com equipe de vendas própria. Elas correspondem ao que o briefing chamou de "Grupo (produto/BU)"? Ou "Equipe" é dimensão à parte de "Grupo (produto/BU)" — e neste caso, onde no dado está o produto/BU?
   RESPOSTA: Elas correspondem ao que o briefing chamou de grupo.

3. [DIMENSÃO — Departamento] "Departamento" nas planilhas = fornecedor/marca distribuída (ex.: DISTRIBUICAO UNILEVER, GALLO, YPÊ; ~81 códigos). Confirmar que é essa a dimensão "Departamento" do briefing (e não, por ex., departamento organizacional/setor da empresa).
   RESPOSTA:  Sim, essa é a dimensão Departamento do briefing

4. [CARDINALIDADE — Departamento × Equipe] Verificado nos dados: os **mesmos 81 departamentos aparecem em todas as 7 equipes** (relação N:N — cada equipe vende de vários fornecedores; cada fornecedor é vendido por várias equipes). Confirmar que a análise de margem desejada é por Departamento **dentro de** cada Equipe (grão Equipe × Departamento), e não Departamento pertencendo a uma única Equipe.
   RESPOSTA: A análise da margem é por departamento dentro de cada equipe.

5. [CHAVE — Departamento] O nome do departamento se repete em códigos diferentes (ex.: cód 1 e cód 2 = "DISTRIBUICAO J. MACEDO"; cód 26 e 60 = "DISTRIBUICAO G DA COSTA"). A chave real é o **CÓD**, não o nome. Confirmar que devemos usar o código como chave da dimensão Departamento (e como tratar nomes duplicados na exibição).
   RESPOSTA: Utilizar código como chave e em casos repetidos eu acredito que seja por ser de "equipes" diferentes mas não tenho certeza. Defina a melhor forma de lidar.

6. [ESCOPO — Equipes por unidade] Matriz tem 7 equipes; Filial Juazeiro tem apenas 6 (não há Canal Flex/Equipe 7 na filial). Confirmar que a Filial não possui Equipe 7 e que isso é esperado (não é dado faltante).
   RESPOSTA: Sim, é esperado. A filial não tem equipe Canal Flex

7. [DIMENSÃO — Sadile vs Sadile Flex] Equipe 6 = "SADILE" e Equipe 7 = "CANAL FLEX / SADILE FLEX". São a mesma empresa em dois canais de venda, ou empresas/BUs distintas? Devem aparecer separadas ou agrupadas sob "Sadile"?
   RESPOSTA:são equipes diferentes. Sadile Flex deve ser tratada como Canal Flex. e Sadile é uma equipe a parte. 

8. [DIMENSÃO — Entidades jurídicas] Os arquivos de Impostos usam razões sociais/CNPJs (SADILE, LUREPRE, CLAUDIROSE) e os de Juros usam Lutiner/Lanandele. Como essas entidades jurídicas se relacionam com as 7 Equipes e com Matriz/Filial? Precisamos de uma dimensão "Entidade jurídica" separada, ou ela é redundante com Equipe/Empresa?
   RESPOSTA: Utilizar entidade jurídica separada. 

## Regras de cálculo (medidas / parâmetros)

9. [MEDIDA — Provisão de perdas] A linha 12 do DRE usa `0,25% × Venda` fixo. Esse percentual é estável e único para todas as equipes/meses? Deve virar um parâmetro editável (para ajuste futuro) ou permanecer fixo em 0,25%?
   RESPOSTA: Deve ser fixo e estável por ora. 

10. [MEDIDA — Rateio] O rateio comercial/adm/financeiro é distribuído proporcionalmente à **venda** de cada equipe. Alguns drivers usam base parcial (ex.: log. externa e financeiro excluem a Equipe 1 do denominador; "Equipe 10" rateia só entre equipes 2-6). Confirmar: (a) o driver de rateio é sempre a venda? (b) essas exclusões de equipes específicas são intencionais?
    RESPOSTA: as exclusões de equipes são intencionais

11. [DADO — Verbas incompletas?] Cada aba mensal de `Verbas.xlsx` tem DUAS tabelas de fornecedores lado a lado (colunas A:C e D:F). O CMV só faz VLOOKUP na tabela da esquerda (`A5:C13`). As verbas da tabela da direita (D:F) estão sendo consideradas em algum lugar, ou há verba não capturada? Qual a lista oficial de verbas do mês?
    RESPOSTA: A planilha "Verbas.xlsx" tem várias tabelas pequenas que representam cada equipe. Por exemplo A5:C13 equipe 1 Lutiner, A17:C25 é equipe Lanandele, A29:C37 é equipe Mirandele, D5:F15 é equipe Neduda, D20:F28 é equipe Neluse, D32:F19 é equipe Sadile. 

12. [MEDIDA — sinal da Verba] Confirmar a convenção: Verba é **redutor** do CMV (na linha 5, `CMV com verbas = CMV − Verbas + Impostos`) e na margem entra somando (`+ verbas`). Ou seja, verba melhora a margem. Correto?
    RESPOSTA: a Verba reduz o CMV. A margem pega o resultado líquido do CMV que é CMV - Verba + Impostos, e faz [Vendas] - [CMV com verbas e impostos] - [Remunerações com encargos vendedores]

## Escopo temporal e de linhas

13. [ESCOPO — Histórico/Evolução] As abas "EVOLUÇÃO" (Total equipes, Equipe 0X) puxam de arquivos de meses anteriores (`Resultado MM.AAAA` em `D:\Dropbox\...` e `Plano de contas.xlsx`) que **não foram fornecidos** na pasta. Como o escopo atual é só abril/2026: confirmamos que ignoramos as abas de evolução/histórico por ora (e que a série temporal começará vazia, com só abril)?
    RESPOSTA: Não considerar evolução. Pode ignorar essas abas. 

14. [ESCOPO — Linhas do DRE] O briefing lista 17 grupos, terminando em "Resultado antes IR e CSLL" (linha 21 da planilha). A planilha continua com linhas 22-36 (EBITDA, Receitas/despesas financeiras, Taxa Trale Master, IR/CSLL, Lucro líquido, Consórcios, Depreciações, Amortizações de empréstimos, Investimentos, Impostos parcelados). Essas linhas estão **fora do escopo** do dashboard, ou devem ser incluídas?
    RESPOSTA: Não devem ser incluídas no momento. 

## Fontes e integridade

15. [FONTE — Comissões %] Em `Comissões e Base de Cálculo`, a coluna "Percentual" mostra ~58,82 para todas as equipes. Isso é % de quê (ex.: participação da matriz na comissão? split matriz/filial?) — não parece ser a alíquota de comissão sobre venda. Esclarecer o significado dessa coluna.
    RESPOSTA:Ignorar essa coluna. 

16. [FONTE — Ajustes manuais embutidos] Vários valores em `Despesas/Report` e em `Rateio` são fórmulas com números digitados à mão (ex.: `=35040+385+1202+...`, depreciação `=19308.22+61047.76`, G9 `+884`). Esses ajustes são recorrentes (todo mês) ou pontuais de abril? Precisamos capturá-los como dado estruturado ou eles ficam embutidos na planilha-fonte a cada fechamento?
    RESPOSTA: No momento não precisa capturar esses dados digitados a mão. 

17. [FONTE — Ajustes de balancete duplicados] Existem dois arquivos de ajuste: `AJUSTES - BALANCETE - ABRIL 26.xlsx` e `AJUSTES - BALANCETE - ABRIL 26 MAYCON & DANILO.xlsx`. Despesas matriz usa só o "MAYCON & DANILO"; Despesas filial usa os dois. Qual é o arquivo/versão **oficial** de ajustes para cada unidade?
    RESPOSTA:utilize de acordo com que está sendo utilizado. Se eles forem iguais, unifique. Mas se são diferentes, utilize os dois de acordo. 

18. [FONTE — Filial duplicada] O arquivo `Resultado 04.2026 matriz.xlsx` contém uma aba interna "Resultado filial" que puxa de `[6]Resultado` (o arquivo `Resultado 04.2026 filial.xlsx`). Ou seja, há duas representações da filial. Qual é a **fonte de verdade** para os números da Filial: o arquivo próprio da filial ou a aba dentro do arquivo matriz?
    RESPOSTA:a fonte da verdade é o arquivo próprio. 

19. [TERMO — G9] O que é "G9" (arquivo `DESPESA G9 - ABRIL 2026 CF`, contas 210.010/013, coluna "Remunerações G9" na aba Comissão)? É um grupo de cargos, um regime de remuneração, ou uma rubrica específica? Isso afeta como nomear a medida.
    RESPOSTA: G9 é uma rúbrica específica de despesas. 

20. [TERMO — Equipe 10 / Desp. Ree] Nas Despesas e no Rateio aparecem "Equipe 10" e "Desp. Ree" além das equipes 1-7. O que é a "Equipe 10" (gerentes/promotores? estrutura?) e "Desp. Ree" é o mesmo que "Despesas reembolsáveis"? Confirmar para não duplicar com a linha 10 do DRE.
    RESPOSTA: Não consegui definir o que é Equipe 10 analise e confirme. e "Desp. Ree" são despesas reembolsáveis.
    CONFIRMADO (investigação): "Equipe 10 (Compartilhados)" é um bucket virtual/compartilhado de custos de Gestores de Vendas e Promotores (não é uma equipe de vendas real), encontrado em `Fl gerentes e promotores` (D25 "Gestores de Vendas", D26 "Promotores"), `Benefícios` (K3) e `Rateio` (B25) — presente tanto no arquivo matriz quanto filial. Corresponde à linha 8 do DRE ("Remuneração Promotores e Gestão"). Não deve ser confundida com a linha 10 do DRE ("Despesas reembolsáveis equipes" = "Desp. Ree").

## Grão do modelo (impacta o star schema)

21. [GRÃO — fato de vendas] O grão transacional mais fino disponível é **Empresa/Equipe × Departamento × Matriz/Filial × Mês** (arquivos CMV Venda / CMV consolidado): venda, CMV, custo última entrada, verba, impostos, comissão, margem. Confirmar que a tabela fato de vendas/margem deve ser construída nesse grão (e não apenas nas 17 linhas agregadas do DRE).
    RESPOSTA: Deve ser construída nesse grão. 

22. [GRÃO — fatos separados] As despesas têm grão diferente (Conta contábil × Centro de custo), impostos/juros têm grão por Conta/Dia/Entidade. Confirmar a estratégia de múltiplas tabelas fato (fMargem, fDespesa, fFinanceiro, fVerba, fBeneficio, fComissao...) conectadas por dimensões comuns (Equipe, Matriz/Filial, Tempo), em vez de uma única fato. (Recomendação técnica — validar direção.)
    RESPOSTA: Confirmar estratégias de tabela fato.

## Revisão de fórmulas — Verbas (aberta em 05/07/2026)

23. [MEDIDA/GRÃO — Rateio da Verba Filial/Matriz] Investigação célula a célula confirmou o cálculo real da verba
    no trio CMV (evidência em `02_analise_formulas.md`, seção CMV consolidado):
    - **Verba Total** (input): `VLOOKUP` em `Verbas.xlsx` por depto/equipe (única fonte de verba real).
    - **Verba Filial** (derivada, rateio): `= (Verba Total ÷ Venda Total do depto) × Venda Filial do depto`
      — i.e. aplica a taxa verba/venda apurada no consolidado sobre a venda da filial. (fórmula literal
      `=IFERROR('[2]Equipe 1'!J5*D5,0)`, verificada numericamente em vários deptos.)
    - **Verba Matriz** (derivada, diferença): `= Verba Total − Verba Filial`
      (`='[1]Equipe 1'!I5-'[2]Equipe 1'!I5`; confere: 96.146,75 − 21.981,08 = 74.165,67).
    O mecanismo está 100% decifrado e batendo. As perguntas remanescentes são de **intenção de negócio /
    modelagem**, não de fórmula:
    (a) Confirmar que a Filial de fato **não possui verba negociada própria** — ela sempre recebe uma parcela
    da verba total do fornecedor proporcional à sua venda (rateio), e a Matriz fica com o resto. Correto?
    (b) No modelo estrela: a verba deve ser gravada no fato apenas no grão **Total (Equipe × Departamento × Mês)**
    e os recortes Matriz/Filial reconstruídos por medida DAX (usando a venda como driver)? Ou preferem
    materializar as três verbas (Total/Filial/Matriz) já calculadas como linhas/colunas do fato?
    (c) O driver do rateio (denominador) é a **venda total** do depto (Matriz+Filial). Confirmar que é a venda o
    driver correto (e não, por ex., a venda líquida de devoluções ou outro critério).
    RESPOSTA: (a) Confirmado. (b) Reconstruir Matriz e Filial via medida DAX — materializar a verba apenas no
    grão Total (Equipe × Departamento × Mês) no fato. (c) Confirmado, venda total do depto é o driver correto.

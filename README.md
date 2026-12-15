# BOOKLET PLANNER

Aplicação desktop em Python para cálculo e visualização de imposição de livretos com grampo ao meio.

## Funcionalidades
- Cálculo automático do próximo múltiplo de quatro.
- Inserção manual opcional de páginas em branco por posição.
- Imposição frente/verso, folha exterior para interior.
- Pré-visualização gráfica de cada folha.
- Tabela de agrupamento.
- Exportação de relatório PDF.
- Presets A3→A4, A4→A5 e opção de formato personalizado.

## Requisitos
- Windows 10/11
- Python 3.10 ou superior (recomendado 3.11+)

## Instalação
Abra o CMD na pasta do projeto e execute:

```bat
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install --upgrade pip
pip install -r requirements.txt
```

## Executar
```bat
python app.py
```

## Testes
```bat
python -m unittest discover -s tests -v
```

## Regra de imposição
Para um total N múltiplo de quatro, na folha i (começando em zero):
- Frente: [N - 2i, 1 + 2i]
- Verso: [2 + 2i, N - 1 - 2i]

Os pares estão apresentados da esquerda para a direita. A aplicação não presume a configuração de viragem duplex da impressora. Faça uma prova para confirmar rotação e orientação do verso.

## Observação sobre formatos
A3→A4 e A4→A5 são presets de papel dobrado. A opção "Personalizado" guarda a designação de formato no relatório; a dimensão física personalizada e marcas de corte/registro são melhorias previstas para uma versão seguinte.

## Limites da versão MVP
- Não importa PDFs nem reorganiza páginas de um PDF original.
- O PDF exportado é um relatório de imposição, não um PDF de produção com páginas de arte colocadas.
- Não calcula sangria, pinça, compensação de dobra (creep), marcas de corte ou perfis específicos de impressoras.
- Para produção, validar sempre com prova física e configuração da máquina.

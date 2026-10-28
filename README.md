# CLP — Controle de Nível de Água

Parte prática da disciplina de **Controladores Lógicos Programáveis** — Engenharia de Computação, Faculdade Martha Falcão.

Um **Arduino Uno** faz o papel de CLP e roda um programa em **Ladder** (OpenPLC). Esse programa liga e desliga a bomba conforme o nível do reservatório. Um **supervisório em Python** (IHM/SCADA didático) conversa com o CLP por **Modbus RTU** pelo cabo USB: mostra o processo, desenha o gráfico, grava CSV e envia comandos e setpoints.

> O Python **não** aciona a bomba diretamente. Quem decide ligar ou desligar é sempre o Ladder.

```
Sensor/botões → [ARDUINO UNO = CLP, Ladder] → LED da bomba (D7)
                          │
                Modbus RTU (USB, 115200)
                          │
             [PYTHON = supervisório]
```

---

## Funcionalidades do supervisório

- Leitura do CLP a cada 0,5 s (nível, setpoints, memórias, saídas e entradas físicas)
- Desenho do reservatório com as linhas MIN/MAX e indicação da bomba
- Gráfico nível × tempo dos últimos 180 s (faixa azul = bomba ligada)
- Comandos remotos: Ligar, Desligar e Reconhecer alarme
- Envio de setpoints em % (convertidos para `%QW3` / `%QW4`)
- Calibração do sensor (marcar vazio e cheio)
- Registro de eventos e gravação de cada ensaio em CSV
- **Modo simulação**, que reproduz a lógica do Ladder para testar a tela sem o Arduino

## Tecnologias utilizadas

- Python 3.14 + Tkinter
- pymodbus (Modbus RTU)
- pyserial
- OpenPLC Editor (Ladder / PLCopen XML)
- Arduino Uno

## Estrutura do projeto

```
main.py                          ponto de entrada (python main.py [--simular])
requirements.txt
src/
   shared/
      constants.py               caminhos, tempos, cores e mapa Modbus do Ladder
      config.py                  leitura/gravação do config.json
      estado.py                  EstadoCLP (fotografia lida a cada ciclo)
   modules/
      modbus/main.py             cliente Modbus RTU real + lista de portas COM
      simulador/main.py          CLP simulado (mesma lógica do Ladder)
      calibracao/main.py         conversão %IW0 ↔ % do reservatório
      registro_csv/main.py       gravação do ensaio em CSV
      interface/
         main.py                 tela do supervisório (Tkinter)
         componentes.py          estilos e lâmpada de painel
         desenho.py              reservatório e gráfico
CLP_Nivel_Agua/                  programa Ladder (plc.xml, beremiz.xml, equivalente em ST)
imagens/                         diagramas (ligações, Ladder, tela)
slides/                          apresentação da parte prática (.pptx)
GUIA_DE_MONTAGEM.md / .pdf       passo a passo completo da montagem
```

## Instalação do ambiente

No PowerShell, dentro da pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Executando

Com o ambiente virtual ativado:

```powershell
python main.py --simular   # testa a tela sem o Arduino
python main.py             # conecta ao Arduino (escolha a porta COM na tela)
```

Para conectar ao Arduino, ele precisa estar gravado pelo OpenPLC com o servidor **Modbus RTU** habilitado (**115200 baud, Slave ID 1**). Feche o OpenPLC Editor e a IDE Arduino antes, porque eles ocupam a porta serial.

## Arquivos gerados

| Arquivo | Conteúdo |
|---|---|
| `config.json` | Porta, Slave ID e calibração do sensor (criado ao conectar ou calibrar) |
| `registros/ensaio_AAAAMMDD_HHMMSS.csv` | Um arquivo por conexão: data/hora, nível, A0, `%IW0`, setpoints e estados |

Os dois ficam fora do Git (`.gitignore`), porque são específicos de cada máquina e de cada ensaio.

## Mapa Modbus

| Variável | Endereço | Modbus | Descrição |
|---|---|---|---|
| Bomba | `%QX0.0` | coil 0 | Saída D7 |
| LEDs sistema / alarme / manual | `%QX0.1`–`%QX0.3` | coils 1–3 | D8, D12, D13 |
| Comandos LIGA / DESLIGA / RECONHECE | `%QX1.0`–`%QX1.2` | coils 8–10 | Pulsos vindos do Python |
| Sistema ON, demanda, alarme, nível baixo/alto | `%QX1.3`–`%QX1.7` | coils 11–15 | Memórias do Ladder |
| Botões e chave (D2–D5) | `%IX0.0`–`%IX0.3` | discrete inputs 0–3 | Entradas físicas |
| Nível (A0) | `%IW0` | input register 0 | `analogRead() × 64` |
| Setpoints mín. / máx. | `%QW3` / `%QW4` | holding registers 3–4 | Escritos pelo supervisório |

Detalhes de ligação, importação do Ladder, gravação e testes estão no [GUIA_DE_MONTAGEM.md](GUIA_DE_MONTAGEM.md).

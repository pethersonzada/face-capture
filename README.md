# Face Capture

**Studio desktop de visão computacional e comparação facial local.**

Protótipo experimental em Python com dois métodos de visão, interface desktop e modo de simulação sem câmera. O fluxo trabalha com uma única referência voluntária por sessão, sem nomes, galeria de pessoas, banco biométrico ou transmissão de imagens.

## O que está disponível

- Interface desktop com estado da câmera, referência temporária e resultado da comparação.
- Modo simulado, com amostras artificiais, para apresentações sem webcam ou dados pessoais.
- Dois métodos opcionais: OpenCV LBPH e Face Recognition (dlib).
- Validação de exatamente um rosto por amostra e tratamento de falhas.
- Processamento local; nenhuma imagem, modelo ou embedding é gravado pela nova versão.
- Testes automatizados sem hardware e workflow de integração contínua.

## Executando

Use Python 3.11 a 3.12 de 64 bits. Tkinter precisa estar instalado para a interface gráfica (no Linux, normalmente o pacote python3-tk). Crie um ambiente virtual:

```bash
python -m venv .venv
```

Ativação no Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Ativação no Linux/macOS:

```bash
source .venv/bin/activate
```

### Demonstração sem biometria

Não exige dependências de visão. A versão gráfica exige Tkinter.

```bash
python -m face_capture
python -m face_capture --headless-demo
```

### Método clássico

```bash
python -m pip install -r requirements.txt
python -m face_capture --engine lbph --camera 0
```

A implementação clássica usa o detector Haar fornecido pelo OpenCV e LBPH em memória. Não instale opencv-python junto de opencv-contrib-python.

### Método de embeddings

```bash
python -m pip install -r requirements-deep.txt
python -m face_capture --engine deep --camera 0
```

O dlib pode precisar de CMake e compilador C++ (Visual Studio Build Tools no Windows). O ambiente de referência tem versões explícitas das dependências diretas; a matriz de compatibilidade completa ainda precisa ser validada.

Os comandos antigos continuam disponíveis: `python codigo-LBPH.py` e `python codigo-face_recognition.py`. Ambos abrem o Studio com o método correspondente.

## Pacote instalável e distribuição

Para instalar a versão de demonstração em um ambiente Python:

```bash
python -m pip install .
face-capture --headless-demo
face-capture-studio
```

Para habilitar o método clássico, use `python -m pip install ".[classic]"`.
O backend de embeddings permanece opcional (`".[deep]"`) e exige uma instalação própria.

O workflow **Distribuição do Studio** gera wheel, código-fonte e um ZIP portátil
Windows x64 com o executável, método clássico, modo simulado e avisos de terceiros.
Após um build aprovado, os artefatos ficam disponíveis na aba Actions. Extraia todo
o ZIP antes de abrir o executável. O executável inclui o comando `--check-runtime` para verificar as bibliotecas clássicas sem câmera. O pacote não é um instalador assinado e não
inclui dlib. Não publique como versão comercial final antes de cumprir o
[checklist de entrega](docs/validacao-comercial.md).

## Fluxo de uso

1. Abra o modo de demonstração.
2. Para usar a câmera, selecione um método real e autorize explicitamente o teste do próprio rosto.
3. Ligue a câmera, mantenha apenas um rosto no quadro e crie uma referência.
4. Compare outra amostra. A distância é apresentada como resultado experimental.
5. Limpe a sessão para descartar a referência ou feche a aplicação.

## Arquitetura

```text
face_capture/
  __main__.py   # CLI, seleção do método e verificação de dependências
  camera.py     # acesso e ciclo de vida da câmera
  engines.py    # adaptadores de visão e simulação
  session.py    # regras de sessão, estado e comparação
  ui.py         # interface Tkinter
tests/          # testes unitários com dados artificiais
.github/workflows/
```

As regras de sessão não dependem de bibliotecas nativas. A interface e a câmera são separadas dos adaptadores, permitindo testar comportamento e evoluir componentes isoladamente. O processamento de amostras é executado em uma única thread de trabalho; não há serviço remoto, multiusuário ou infraestrutura distribuída.

## Validação

```bash
python -m unittest discover -s tests -v
python -m compileall -q face_capture tests
```

Os workflows validam lógica, bibliotecas clássicas, GUI simulada em display virtual, instalação do wheel e execução de teste do pacote portátil. A instalação opcional do dlib e o comportamento da webcam física ainda exigem validação específica.

## Segurança de dependências

A distribuição executa `pip-audit` nas dependências clássicas e publica o relatório. O resultado verifica avisos conhecidos de pacotes Python; não é auditoria das bibliotecas nativas, modelos ou aplicação. Distribuição comercial permanece condicionada a revisão humana e correção de alertas relevantes.

## Limites e privacidade

- O resultado é distância, não porcentagem de confiança, prova de identidade ou decisão de acesso.
- Os parâmetros 0,55 e 70 são herdados da versão anterior e não foram validados para uso operacional. Os valores entre os métodos não são comparáveis.
- A simulação verifica o fluxo de software, não a precisão biométrica.
- Não há detecção de ataques com fotografias, avaliação independente de desempenho, autenticação, auditoria de segurança ou certificação de conformidade.
- Não use para controle automatizado de presença, vigilância ou acesso, especialmente de crianças e adolescentes. Qualquer piloto institucional exige análise jurídica, técnica e de privacidade, alternativa não biométrica e revisão humana.
- A versão não importa dados antigos automaticamente. Se existirem diretórios Projeto/ ou face-detector/ de versões anteriores, remova-os com segurança quando não forem mais necessários. O .gitignore não apaga dados já publicados.
- A limpeza de sessão remove referências mantidas pela aplicação; não garante apagamento físico de RAM, swap ou dumps do sistema operacional.

## Licença

MIT. Consulte [LICENSE](LICENSE). Dependências e modelos de terceiros têm licenças próprias que precisam ser revisadas antes de distribuição comercial.

# Face Recognition Studio

**Central desktop de presença local • v0.3.2**

Aplicação experimental para terminal supervisionado, com cadastro administrativo, registro manual, comparação facial de adultos voluntários e relatórios locais. Não é um sistema certificado de identidade, segurança ou controle de portas.

## Funcionalidades

- Cadastro de nome, matrícula única, função ou turma; busca, ativação, desativação e exclusão.
- Cadastro facial opcional de 3 a 8 amostras distintas, capturadas pela webcam ou importadas de arquivos JPG/PNG. Rejeita quadros sem rosto, com múltiplos rostos ou qualidade insuficiente.
- Descritores versionados no SQLite; a aplicação não copia nem salva fotografias.
- Operação contínua com um rosto por quadro e registro de presença por correspondência experimental; resultado sem equivalência a porcentagem de confiança.
- Alternativa de registro manual por matrícula, disponível sem biometria.
- Intervalo entre registros configurável (60 segundos por padrão), inclusive após reiniciar o programa.
- Relatórios com filtros por período e matrícula; exportação CSV UTF-8 e Excel XLSX.
- Aviso inicial, autorização individual, revogação de biometria e exclusão de cadastro e histórico.
- Demonstração sem câmera preservada.

## Windows x64

Na aba **Actions**, abra uma execução aprovada do workflow **Distribuição do Studio** e baixe o artefato `face-capture-studio-0.3.2-windows-x64`. Extraia o ZIP externo e depois `FaceCaptureStudio-0.3.2-Windows-x64.zip`. Mantenha a pasta completa e abra `FaceCaptureStudio.exe`. Verifique o SHA-256 do ZIP com `Get-FileHash`.

O executável inclui o método clássico LBPH; o backend opcional de embeddings dlib exige instalação Python separada e não está incluído. O executável é portátil, não assinado e não possui certificação comercial.

## Instalação Python

Python 3.11 ou 3.12 de 64 bits, Tkinter (no Linux, normalmente python3-tk), ambiente virtual:

```bash
python -m venv .venv
# Ative o ambiente conforme seu sistema operacional.
python -m pip install ".[classic]"
face-capture-studio
```

Ou use diretamente:

```bash
python -m pip install -r requirements.txt
python -m face_capture --operations --engine lbph
python -m face_capture --headless-demo
python -m face_capture --check-runtime
python -m face_capture --check-mvp
```

Método opcional de embeddings:

```bash
python -m pip install -r requirements-deep.txt
python -m face_capture --operations --engine deep
```

O dlib pode exigir CMake e compilador C++. Esse backend não foi validado no pipeline Windows. Os descritores dos dois métodos são incompatíveis; ao mudar o método, recadastre a biometria com autorização. Os atalhos antigos continuam abrindo a demonstração temporária.

## Operação

1. Abra a central e leia o aviso de uso. Cadastre a pessoa na aba Pessoas.
2. Para usar biometria, selecione uma pessoa adulta que tenha autorizado explicitamente, inicie a captura ou importe fotos próprias e salve pelo menos três amostras diferentes.
3. Na aba Operação, confirme supervisão e participantes autorizados, configure o intervalo e ligue a câmera. Mantenha somente um participante no quadro.
4. O resultado experimental é registrado localmente se aceito pelo método e se não houver registro recente. O operador deve revisar erros e usar o registro manual quando necessário.
5. Na aba Relatórios, filtre período e matrícula e exporte CSV ou XLSX. O filtro usa o horário local do computador; os registros são armazenados como segundos UTC.
6. Desative uma pessoa para interromper registros; revogue biometria para excluir descritores mantendo presença anterior; exclua a pessoa para remover também seu histórico.

## Armazenamento e arquitetura

O diretório é criado automaticamente, independentemente da localização do executável:

- Windows: `%LOCALAPPDATA%\FaceCaptureStudio\presenca.sqlite3`
- Linux: `${XDG_DATA_HOME:-~/.local/share}/FaceCaptureStudio/presenca.sqlite3`
- macOS: `~/Library/Application Support/FaceCaptureStudio/presenca.sqlite3`

Banco com chaves estrangeiras, índices, transações, consultas parametrizadas e `secure_delete`. Descritores ficam em BLOBs, sem uma pasta de fotos. O desktop consulta apenas o endpoint público de saúde da API, sem enviar cadastros, históricos ou biometria. O banco não tem criptografia própria: restrinja o acesso à conta do sistema e use criptografia de disco adequada. Backups, arquivos exportados e fotos de origem não são apagados pelo aplicativo.

```text
face_capture/
  storage.py       SQLite, cadastros e cooldown transacional
  biometrics.py    descritores e índice local em memória
  reports.py       exportação CSV e XLSX
  operations.py    interface administrativa e fluxo de operação
  camera.py        ciclo de vida da webcam
  session.py       demonstração temporária
  engines.py       adaptadores da demonstração
  selfcheck.py     teste integrado com dados artificiais
tests/             testes unitários e de interface
.github/workflows/ validação, auditoria e empacotamento
```

O MVP é de estação única, com processamento serial em thread de trabalho e comparação em memória proporcional ao número de amostras. Não possui servidor, autenticação administrativa própria, sincronização, suporte multiunidade ou garantia de capacidade em grande escala.

## Integração com a plataforma

- Site: https://face-recognition-frontend-rho.vercel.app
- API: https://face-recognition-backend-dt95.onrender.com/health
- O desktop verifica disponibilidade em uma thread independente; o registro e a exportação continuam no SQLite, mesmo sem rede.
- Para desativar qualquer consulta, configure FACE_RECOGNITION_OFFLINE=1 antes de abrir a aplicação.
- `python -m face_capture --check-cloud` verifica a conectividade. Não há sincronização administrativa, autenticação remota nem envio de dados biométricos nesta versão.

## Testes e distribuição

```bash
python -m unittest discover -s tests -v
python -m face_capture --check-mvp
```

O CI executa testes Windows/Linux, testes em display virtual e OpenCV com dados artificiais, instalação do wheel, execução do pacote portátil e auditoria de dependências. Aprovação desses testes não mede precisão facial, segurança de bibliotecas nativas ou funcionamento em uma webcam real.

## Privacidade e limites

A autorização individual é registrada com a versão do aviso. A opção manual deve estar disponível sem prejuízo à pessoa. Não use para vigilância, reconhecimento de transeuntes, menores ou autorização automática de portas. A qualidade de imagem e os limiares biométricos são heurísticas experimentais, sem calibração independente; não representam probabilidade nem impedem ataques por fotografia. Resultados de presença exigem supervisão e correção humana.

O aviso e a revogação são controles técnicos iniciais, não certificação de conformidade com LGPD. Antes de implantação, o responsável deve avaliar finalidade, base legal, necessidade, retenção, direitos do titular, segurança, auditoria e alternativa não biométrica. Consulte o [checklist comercial](docs/validacao-comercial.md).

## Licença

MIT, conforme [LICENSE](LICENSE). Dependências e modelos de terceiros têm licenças próprias. A distribuição exige revisão de avisos e componentes nativos.

Marca oficial: `face_capture/assets/brand.svg`. A interface usa PNG derivado; o executável inclui ICO de 256, 64, 32 e 16 px. O CI inspeciona o recurso PE do executável.

### Verificação de integridade no PowerShell

Na pasta que contém o ZIP interno da distribuição, execute:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\FaceCaptureStudio-0.3.2-Windows-x64.zip'
```

Compare o campo `Hash` com o SHA-256 publicado por uma fonte confiável da mesma distribuição, quando disponível. Calcular o hash isoladamente não autentica a origem do arquivo.

### Iniciar sem consulta de rede

No PowerShell:

```powershell
$env:FACE_RECOGNITION_OFFLINE = '1'
python -m face_capture --operations --engine lbph
```

Em shells POSIX:

```bash
FACE_RECOGNITION_OFFLINE=1 python -m face_capture --operations --engine lbph
```

A configuração vale para o processo iniciado com esse ambiente.

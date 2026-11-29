# Checklist de entrega — Face Capture Studio

Escopo: demonstração desktop local, voluntária, sem armazenamento de dados
biométricos e sem decisões automáticas de presença, identidade ou acesso.

## Verificação automatizada

- [ ] Testes unitários em Windows e Linux.
- [ ] Importação das bibliotecas clássicas e comparação de matrizes artificiais.
- [ ] Interface gráfica em display virtual (sem câmera real).
- [ ] Construção e instalação do wheel em ambiente limpo.
- [ ] Construção e execução de teste do pacote portátil Windows.
- [ ] Inventário de versões e avisos de terceiros.
- [ ] Auditoria de vulnerabilidades de pacotes Python; revisão separada de bibliotecas nativas.

## Aceite em equipamento real

- [ ] Windows 10/11, instalação em usuário comum, sem Python pré-instalado.
- [ ] Abrir a interface, redimensionar, executar comparação simulada e limpar sessão.
- [ ] Câmera indisponível, ocupada e desconectada: erro legível, sem travamento permanente.
- [ ] Com autorização voluntária do próprio adulto, abrir câmera, criar referência e limpar.
- [ ] Cancelar autorização durante processamento; conferir descarte de resultado.
- [ ] Fechar, reabrir e verificar ausência de referência anterior e de arquivos biométricos.
- [ ] Avaliar acessibilidade, resolução e consumo de memória no equipamento-alvo.

## Condições para distribuição paga

- [ ] Revisão do inventário de licenças, modelos, avisos de terceiros e dependências transitivas.
- [ ] Auditoria de segurança, atualização de dependências e revisão de vulnerabilidades.
- [ ] Validação independente de desempenho, limitações e riscos para o uso pretendido.
- [ ] Definição de escopo comercial, suporte, atualização, política de privacidade e documentação.
- [ ] Assinatura digital do executável, quando aplicável.

A conclusão de um workflow não comprova segurança, conformidade jurídica ou
acurácia biométrica. O pacote Windows não é um instalador assinado. Não é
autorizado como mecanismo de vigilância, controle de acesso ou chamada escolar.

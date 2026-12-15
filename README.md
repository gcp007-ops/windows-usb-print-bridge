# Windows USB Print Bridge

[English](README.en.md) · [Baixar a versão 0.1.2](https://github.com/gcp007-ops/windows-usb-print-bridge/releases/tag/v0.1.2) · [Licenças](NOTICE.md)

Compartilhe uma impressora USB pelo computador Windows para imprimir pelo Mac, iPhone, iPad ou Android na mesma rede. O computador recebe o documento por IPP, converte as páginas e as envia ao driver instalado. A impressora pode ficar com o Wi-Fi desligado.

**Versão experimental.** A implantação original imprimiu em uma Epson EcoTank L4260 pelo macOS e pelo Android com Mopria. A edição genérica passou por testes de detecção e protocolo. Outras marcas, iPhone e iPad ainda precisam de validação física. O projeto é independente e não tem certificação da Apple ou da Mopria Alliance.

## Começar

1. Use Windows 11 x64 e instale o [Python 3.14 x64](https://www.python.org/downloads/windows/) com o comando `py`. Imprima uma página pelo Windows para conferir o driver.
2. Conecte o PC a uma única rede física privada de confiança. Baixe o ZIP da versão e extraia a pasta inteira em um local onde possa gravar arquivos.
3. Abra **Start.cmd** como usuário comum. Na primeira execução, ele baixa as dependências do PyPI em uma pasta isolada, executa um teste sem papel e lista as filas locais.
4. Escolha a impressora, confirme a publicação com **s** e responda **s** a **Sem janela?** para usar o ícone na bandeja. **Enter** mantém a janela do terminal. Deixe o PC acordado.
5. No Mac, adicione a fila em Impressoras e Scanners. No iPhone ou iPad, use Compartilhar → Imprimir. No Android, use o serviço de impressão padrão ou ative o [Mopria Print Service](https://mopria.org/print-from-android). Comece com uma página.

## Ícone ao lado do relógio

No modo silencioso, procure a impressora azul na área de notificação do Windows. Se estiver oculta, abra a seta **^** e arraste o ícone para perto do relógio.

- **Clique esquerdo** mostra o estado informado pelo Windows, a porta e o número de trabalhos na fila.
- **Clique direito** abre o menu com **Iniciar**, **Parar**, **Reiniciar** e **Parar e sair**. Parar mantém o ícone disponível. Parar e sair fecha também o menu até a próxima execução.
- Verde indica compartilhamento ativo, cinza indica que está parado e amarelo indica uma operação em andamento. O ícone não confirma que saiu papel.

O encerramento aguarda a requisição atual. Os trabalhos já entregues ao Windows continuam na fila. O Control.cmd continua disponível na mesma sessão. No modo com terminal, use Ctrl+C quando a fila estiver vazia.

## Rede e privacidade

**Qualquer aparelho na sub-rede pode enviar documentos.** A impressão usa IPP sem senha e sem criptografia. Os nomes da fila e do computador são anunciados na rede. Use somente em uma LAN confiável, sem encaminhar portas no roteador. A ponte requer um IPv4 privado com prefixo de /16 a /30.

A inicialização não altera o firewall. Se necessário, crie regras de entrada no Firewall do Windows com Segurança Avançada restritas ao interpretador usado pela ponte, ao perfil Privado, à interface física e à sub-rede local. TCP 631 recebe os trabalhos. UDP 5353 permite a descoberta mDNS. Uma regra de bloqueio explícita pode prevalecer. A permissão para o mesmo interpretador pode alcançar outros programas Python nessas portas. Mantenha as proteções do Windows ativas.

O programa usa arquivos temporários para imprimir. O registro de erros fica em `%LOCALAPPDATA%\WindowsUsbPrintBridge\airprint_bridge.log` e pode conter caminhos locais. Revise antes de compartilhar. Não publique documentos, senhas, dados pessoais ou registros completos.

## Se a impressora não aparecer

- Abra `http://IP-DO-PC:631/` no celular com o endereço exibido pelo aplicativo. Se falhar, confira o perfil da rede, firewall, VPN e isolamento de clientes no Wi-Fi.
- Se a página abrir, verifique multicast e o serviço de impressão do celular. Clientes com configuração manual podem usar `ipp://IP-DO-PC:631/ipp/print`.
- Se o documento não sair, confira se a fila do cliente está pausada e consulte a fila USB no Windows antes de repetir. A confirmação IPP indica entrega ao Windows. O aplicativo não acompanha a saída física nem cancela trabalhos já entregues.
- Se o Windows bloquear algum arquivo, consulte o histórico de proteção e registre a versão e a mensagem na [página de problemas](https://github.com/gcp007-ops/windows-usb-print-bridge/issues).

## Escopo da primeira versão

Uma fila por vez, portas locais USB seguidas de números, DOT4 ou DOT4_ seguidas de números. A seleção ignora filas de rede e virtuais em outras portas. Impressão simples, opções de papel genéricas, trabalhos de até 64 MiB, envio de até 120 segundos. Formatos anunciados incluem PDF, JPEG, PNG, URF e PWG Raster. Os recursos reais variam com o driver. Sem digitalização, monitor de tinta ou instalação automática como serviço. Para iniciar ao entrar no Windows, consulte [operação](USAGE.md).

Baseado no [Windows-AirPrint-Bridge de Salman Asmat](https://github.com/salmanasmat/Windows-AirPrint-Bridge/tree/431cd10e55bc09a74bdc186c367ff56514261710). Código sob [GPLv3](LICENSE). Consulte os [avisos das dependências e a oferta do código-fonte](NOTICE.md).

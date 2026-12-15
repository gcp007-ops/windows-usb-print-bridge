# Operação / Operation

Na pasta extraída, use o PowerShell. O Start.cmd automatiza a preparação inicial e a escolha da fila. Os comandos abaixo permitem fazer as mesmas etapas separadamente.

In the extracted directory, use PowerShell. Start.cmd automates setup and printer selection. To run each step separately use the commands below.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe lan.py --test
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe lan.py --list
.\.venv\Scripts\python.exe lan.py --choose
```

O teste IPP usa a interface local e uma fila simulada. Para conferir rede e fila sem iniciar o servidor, substitua NOME pelo nome exato e use o primeiro comando abaixo. O segundo comando inicia a publicação imediatamente, sem confirmação.

The IPP self-test uses loopback and a mock queue. Replace NAME with the exact queue name. The first command checks the network and queue without sharing. The second starts sharing immediately without prompting.

```powershell
.\.venv\Scripts\python.exe lan.py --check --printer "NAME"
.\.venv\Scripts\python.exe lan.py --printer "NAME"
```

## Segundo plano / Background

```powershell
.\.venv\Scripts\python.exe lan.py --printer "NAME" --background
.\.venv\Scripts\python.exe lan.py --status
.\.venv\Scripts\python.exe lan.py --stop
```

O modo silencioso inclui um ícone na bandeja do Windows. Use o botão direito para reiniciar ou parar. Para mudar a impressora ou atualizar, escolha **Parar e sair** antes de usar Start.cmd. O iniciador fecha após a confirmação de que a ponte iniciou. Abra Control.cmd na mesma sessão do Windows para ver o estado da ponte e, se quiser, digite STOP. O encerramento aguarda a requisição atual. A fila USB do Windows continua processando trabalhos já recebidos. Não há controle remoto por HTTP. O estado local não garante que a impressora esteja ligada. Confira os registros em %LOCALAPPDATA%\WindowsUsbPrintBridge.

Background mode includes a tray icon. Right-click to restart or stop. To change printers or upgrade, use **Stop and exit** before launching Start.cmd again. The launcher exits after the bridge signals readiness. Open Control.cmd in the same Windows session to check status or type STOP to stop after the current request. Windows continues processing jobs already submitted. There is no HTTP management endpoint. Local status does not confirm physical printer readiness. Check logs in %LOCALAPPDATA%\WindowsUsbPrintBridge.

## Início opcional / Optional logon task

No Agendador de Tarefas, use a conta comum, somente quando conectada, com atraso de 20 segundos após o login. Para iniciar sem janela, preencha os campos abaixo. Substitua NAME pelo nome exato da fila e use caminhos completos. A tarefa mantém o ícone disponível durante a sessão e usa o mesmo python.exe da impressão em primeiro plano. Pare a versão anterior antes de atualizar. Para desinstalar, pare a ponte, remova a tarefa e as regras criadas para ela e exclua a pasta extraída.

In Task Scheduler, use the regular user only when logged on with a 20-second delay. For silent startup set the following fields, replacing NAME with the exact queue name and using absolute paths. The task keeps the tray controller running in the session and uses the same python.exe as console mode. Stop the previous version before updating. To uninstall, stop the bridge, remove the task and firewall rules you added, then remove the extracted folder.

| Campo / Field | Valor / Value |
| --- | --- |
| Programa / Program | `.venv\Scripts\pythonw.exe` |
| Argumentos / Arguments | `quiet.pyw --printer "NAME"` |
| Iniciar em / Start in | Pasta extraída / Extracted folder |

Ao atualizar a tarefa da versão 0.1.1, altere também a pasta de trabalho para a nova versão. Para manter o console, escolha python.exe e troque quiet.pyw por lan.py. Para um novo login automático, a tarefa deve continuar habilitada.

When upgrading the 0.1.1 task, update its working directory to the new version as well. For console mode choose python.exe and replace quiet.pyw with lan.py. Keep the task enabled to start the bridge at the next logon.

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

## Início opcional / Optional logon task

No Agendador de Tarefas, use a conta comum, somente quando conectada, e o gatilho de entrada do usuário com atraso de 20 segundos. Em Programa, escolha o caminho completo de `.venv\Scripts\python.exe`. Em Argumentos, use `lan.py --printer "NOME"`. Em Iniciar em, indique a pasta extraída. Não execute duas instâncias. Se mudar de rede, confira o perfil antes de reiniciar. Para desinstalar, pare a ponte, remova a tarefa e as regras criadas para ela e exclua a pasta extraída.

In Task Scheduler select the regular user, run only when logged on, and add a logon trigger with a 20-second delay. Set Program to the full path of `.venv\Scripts\python.exe`, Arguments to `lan.py --printer "NAME"`, and Start in to the extracted directory. Run only one instance. Check the profile before restarting on a different network. To uninstall, stop the bridge, remove its task and any rules you added for it, then remove the extracted folder.

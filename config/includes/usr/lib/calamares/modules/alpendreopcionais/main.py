#!/usr/bin/env python3
# Alpendre OS: instala os opcionais marcados na tela "Opcionais".
#
# A tela (netinstall) só guarda os pacotes escolhidos. Aqui eles viram os grupos de
# /usr/lib/alpendre/opcionais (com só parte dos pacotes, "terminal:git,htop"), e a internet
# é verificada de novo, na hora de instalar (a pessoa pode ter conectado depois da
# primeira tela). Sem internet, as escolhas ficam anotadas e o "Programas opcionais"
# instala depois. Quem faz o trabalho é /usr/lib/alpendre/opcionais, dentro do sistema novo.
import urllib.request

import libcalamares

GRUPOS = {
    "digitacao": ['alpendre-digitacao'],
    "nvidia": ['nvidia-driver'],
    "fontes-ms": ['ttf-mscorefonts-installer'],
    "corporativo": ['entrar-dominio', 'pasta-scanner', 'vpn-sstp', 'vpn-pptp'],
    "brave": ['brave-browser'],
    "chrome": ['google-chrome-stable'],
    "onlyoffice": ['onlyoffice-desktopeditors'],
    "anydesk": ['anydesk'],
    "thincast": ['thincast'],
    "virt": ['virt-manager'],
    "steam": ['steam'],
    "epic": ['epic-games-launcher'],
    "jogos": ['gamemode', 'mangohud', 'protonup-qt'],
    "terminal": ['git', 'gh', 'curl', 'htop', 'tmux', 'vim', 'fzf', 'ripgrep', 'bat'],
    "rede": ['nmap', 'tcpdump', 'traceroute', 'bind9-dnsutils', 'whois'],
    "dev": ['python3-pip', 'nodejs', 'npm', 'build-essential'],
}
JA_VEM = {"digitacao", "corporativo"}   # já vêm instalados; o que ficar desmarcado é removido
SCRIPT = "/usr/lib/alpendre/opcionais"


def pretty_name():
    return "Programas opcionais"


def pacotes_marcados():
    pacotes = set()
    for op in libcalamares.globalstorage.value("packageOperations") or []:
        for chave in ("install", "try_install"):
            for item in op.get(chave, []) or []:
                pacotes.add(item.get("package", "") if isinstance(item, dict) else str(item))
    return pacotes


def escolhidos():
    pacotes = pacotes_marcados()
    ids = []
    for gid, todos in GRUPOS.items():
        marcados = [p for p in todos if p in pacotes]
        if not marcados:
            continue
        ids.append(gid if len(marcados) == len(todos) else gid + ":" + ",".join(marcados))
    return ids


def a_remover():
    """O que já vem no sistema e ficou desmarcado: o grupo todo ou só parte ("corporativo:vpn-pptp")"""
    pacotes = pacotes_marcados()
    ids = []
    for gid in sorted(JA_VEM):
        fora = [p for p in GRUPOS[gid] if p not in pacotes]
        if fora:
            ids.append(gid if len(fora) == len(GRUPOS[gid]) else gid + ":" + ",".join(fora))
    return ids


def tem_internet():
    for url in ("https://networkcheck.kde.org", "http://connectivity-check.ubuntu.com",
                "https://www.google.com"):
        try:
            with urllib.request.urlopen(url, timeout=8) as r:
                if 200 <= r.status < 400:
                    return True
        except Exception as e:
            libcalamares.utils.debug("Sem resposta de {}: {}".format(url, e))
    return False


def run():
    ids = escolhidos()
    libcalamares.utils.debug("Opcionais escolhidos: {}".format(ids))
    for i in a_remover():
        libcalamares.utils.target_env_call([SCRIPT, "remover", i])
    baixar = [i for i in ids if i.split(":")[0] not in JA_VEM]
    if not baixar:
        return None
    libcalamares.job.setprogress(0.1)
    if not tem_internet():
        libcalamares.utils.warning("Sem internet: opcionais ficam para o 'Programas opcionais'")
        libcalamares.utils.target_env_call([SCRIPT, "guardar"] + baixar)
        return None
    total = len(baixar)
    for n, i in enumerate(baixar):
        r = libcalamares.utils.target_env_call([SCRIPT, "instalar", i])
        if r != 0:
            libcalamares.utils.warning("Opcional {} ficou pendente (código {})".format(i, r))
        libcalamares.job.setprogress(0.1 + 0.9 * (n + 1) / total)
    return None

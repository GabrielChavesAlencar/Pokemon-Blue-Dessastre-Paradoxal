# MapID Android — prévia do Lab

[Fazer download do instalador](https://raw.githubusercontent.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/qa/mapid-m03-source-bootstrap/downloads/android-mapid/INSTALAR-MAPID-ANDROID.py). Não inclui jogo, arquivos de áudio, APK ou saves. Esta é a prévia com sete mapas do laboratório, não a versão completa das regiões. A prévia usa uma pasta própria no Download; não substitui Blue-Android-Novo nem migra saves.

No Termux, instale as dependências somente se faltarem (`pkg install -y python git curl`). Autorize armazenamento com `termux-setup-storage` se ainda não estiver configurado. Jogo e JoiPlay ainda precisam ser testados no aparelho com esta distribuição.

Instale agora e use novamente para consultar a última prévia publicada neste canal:

```bash
cd ~ && curl -fL --retry 2 'https://raw.githubusercontent.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/qa/mapid-m03-source-bootstrap/downloads/android-mapid/INSTALAR-MAPID-ANDROID.py' -o INSTALAR-MAPID-ANDROID.py && GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.version GIT_CONFIG_VALUE_0=HTTP/1.1 python -u ./INSTALAR-MAPID-ANDROID.py
```

A primeira vez busca a base original fixada pelo projeto; enquanto for a mesma revisão e os arquivos principais estiverem intactos, não baixa nem copia o jogo novamente. Para uma conferência integral da prévia, rode `python ~/INSTALAR-MAPID-ANDROID.py --verificar`. Abra no JoiPlay somente o `Game.exe` do caminho impresso e escolha `MapID Lab (Preview)`. Não importe seus saves pessoais.

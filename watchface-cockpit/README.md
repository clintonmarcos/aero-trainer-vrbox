# Watch face "Cockpit" (Wear OS)

Mostrador analógico em Watch Face Format para o Galaxy Watch8 44 mm (SM-L335F, 480x480).

Bateria ("FUEL"), passos, batimentos, data, horizonte artificial que segue o pulso, radar,
luzes piscantes, animação ao acender a tela, modo sempre ligado e 4 cores.

## Gerar

    python3 tools/generate.py              # imagens e XML
    python3 tools/preview.py /tmp/previa   # prévia simulada (precisa de Pillow)
    ANDROID_JAR=... BUILD_TOOLS=... bash tools/build.sh

## Instalar no relógio

1. No relógio: Configurações > Sobre o relógio > Informações do software > toque 5 vezes em "Versão do software".
2. Configurações > Opções do desenvolvedor: ative "Depuração ADB" e "Depuração sem fio".
3. Com o computador no mesmo Wi-Fi, abra "Parear novo dispositivo" e rode:

        adb pair IP:PORTA_DE_PAREAMENTO        (digite o código)
        adb connect IP:PORTA                   (a porta da tela "Depuração sem fio")
        adb install -r cockpit.apk

4. Segure o mostrador atual, adicione um novo e escolha "Cockpit".

# Mirada

Teleprompter på norsk bokmål for Windows og macOS. Skriv eller lim inn et manus,
plasser teksten ved kameraet og la den rulle mens du snakker. Lydnivået måles
lokalt: appen gjenkjenner ikke ord og sender ikke mikrofonopptak til en server.

## Installasjon

Windows- og Mac-pakkene er under utvikling. Arbeidsflyten **Windows og macOS**
bygger testpakker i GitHub Actions på pull requests og ved manuell kjøring.
Last ned artefakten for din plattform fra en vellykket kjøring.
Det er foreløpig ikke publisert en ferdig, signert Windows-/Mac-utgave.

### Windows

For å starte Mirada fra én fil, last ned `Mirada-VERSJON-Windows-x64-Portable.exe` fra
**Artifacts** i [Windows og macOS-arbeidsflyten](https://github.com/eirikyven-gif/mirada/actions/workflows/desktop.yml).
Legg filen i en mappe du kan skrive til, og dobbeltklikk den. Python, Qt og lydavhengighetene følger med i filen.

Den portable ZIP-pakken er også tilgjengelig. Pakk ut hele arkivet og start
`Mirada.exe` fra den utpakkede mappen.

Kjør `Mirada-VERSJON-Windows-x64-Setup.exe`. Installasjonen gjelder bare din
bruker, under `%LOCALAPPDATA%\Programs\Mirada`, og ber ikke om administratorrettigheter.
Python, Qt og lydavhengigheter følger med. Start Mirada fra Start-menyen.
Avinstaller via Windows-innstillingene; egne manus og innstillinger beholdes.
Windows ARM er ikke en egen testet målplattform i denne versjonen.

### macOS

Velg diskbildet for Apple Silicon (`arm64`) eller Intel (`x86_64`). Åpne det,
og kopier `Mirada.app` til `~/Applications`, altså Applications-mappen i din
hjemmemappe. Opprett mappen i Finder hvis den mangler. Ikke kopier til den
systemomfattende `/Applications` dersom det krever administratorpassord.
Start appen fra `~/Applications` og løs ut diskbildet.

Testpakkene er ikke Developer ID-signert eller notarisert og kan bli blokkert
av macOS. Windows-testpakkene er heller ikke utgiversignert og kan gi
SmartScreen-varsel. Offentlig distribusjon gjenstår til signering og testing
på faktiske maskiner er utført. Ikke slå av systemets sikkerhetsfunksjoner.

På jobbmaskiner kan organisasjonens regler begrense installasjon selv om
pakken ikke krever administratorrettigheter. Mikrofontilgang er en egen,
vanlig brukertillatelse. På Mac kan den endres under Systeminnstillinger >
Personvern og sikkerhet > Mikrofon.

## Bruk

1. Skriv eller lim inn manus. Velg overskrift, liste eller utheving i formateringslinjen.
   Både **Overskrift 1** og **Overskrift 2** oppretter en seksjon i teleprompteren.
2. Velg **Innstillinger** for skjerm, kameraplassering, skrift og mikrofon.
3. Velg **Start teleprompter**. Appen teller ned før teksten ruller.

| Tast | Handling |
|---|---|
| Mellomrom | Pause / fortsett |
| ↑ / ↓ | Raskere / saktere |
| Page Up / Page Down | Forrige / neste seksjon |
| 1–9 | Gå til seksjon |
| Home | Tilbake til starten |
| V | Slå mikrofonstyring av/på |
| N | Bytt kamerastripe / flytende vindu |
| ← / → | Flytt kamerastripen; Shift gir større steg |
| M | Speilvisning |
| + / − | Skriftstørrelse |
| Esc | Lukk teleprompteren |

Musehjulet ruller manuelt. Pekeren over teksten setter den på pause når dette
er aktivert. Bruk mikrofonkalibreringen i et stille rom. Uten mikrofontilgang
ruller teksten med fast hastighet.

Manuset lagres automatisk hvert femte sekund og når appen lukkes normalt.
Bruk **Lagre som** for å ha en egen kopi. Bare ren tekst og Markdown støttes.

| Plattform | Innstillinger og automatisk lagret manus |
|---|---|
| Windows, portabel | `data\mirada` ved siden av `.exe`-filen |
| Windows | `%LOCALAPPDATA%\Mirada` |
| macOS | `~/Library/Application Support/Mirada` |
| Linux | `$XDG_CONFIG_HOME/mirada` eller `~/.config/mirada` |

Filnavnet `guion.md` beholdes internt for kompatibilitet. Tidligere data i
Linux-mappen kopieres ved første gangs opprettelse av den nye datamappen.
Appen skriver aldri over et nyere manus som allerede ligger der.

Fjernkontrollen fra originalappen er beholdt og oversatt, men er av som standard.
Den krever samme lokale nettverk, og brannmuren kan be om nettverkstilgang.
Appen trenger ikke nettverk for vanlig teleprompterbruk.

Teleprompteren er et eget vindu. Synlighet over fullskjermsapper, ulike
skrivebord/Spaces og oppførsel under skjermdeling må testes per plattform.
Appen garanterer ikke at manuset skjules ved skjermdeling.

## Utvikling

Python 3.10 eller nyere. Opprett et virtuelt miljø og installer:

```sh
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest
python -m mirada
```

På Linux brukes `QT_QPA_PLATFORM=offscreen` ved tester uten skjerm. Se
[plattformbygg og verifisering](docs/desktop.md) for installasjonspakker,
signering og manuell akseptansetest. Linux-pakkene fra originalprosjektet er
beholdt; se [engelsk veiledning](README.en.md).

## Lisens

[MIT](LICENSE). Qt for Python (PySide6) distribueres under LGPL-3.0.
Opprinnelig prosjekt: [jleiva831/mirada](https://github.com/jleiva831/mirada).

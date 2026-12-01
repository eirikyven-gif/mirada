# Windows og macOS: bygg og verifisering

Én Python/Qt-kodebase, egne installasjonspakker for Windows x64, macOS Apple
Silicon og macOS Intel. Ingen systemtjenester, drivere, automatisk oppdatering
eller systemomfattende installasjon. De eksisterende Linux-byggene er beholdt.

## Bygg lokalt på målplattformen

```sh
python -m pip install -e ".[dev]" pyinstaller==6.22.3
python -m PyInstaller --noconfirm packaging/desktop/mirada.spec
```

På Windows ligger den frittstående `Mirada-VERSJON-Windows-x64-Portable.exe` og
mappen `Mirada` i `dist/`. Den frittstående filen pakker avhengighetene ut i en
midlertidig mappe ved oppstart og lagrer brukerdata i `data\mirada` ved siden av
programfilen. GitHub Actions tester oppstart med bare `.exe`-filen i en tom mappe.
Mac-bygget er en `.app`. PyInstaller samler Qt-plugins,
oversettelser og sounddevice/PortAudio via sine standardhooks. Sjekk at PortAudio
faktisk følger med hver arkitektur; dette kan ikke bekreftes av Linux-tester.

Windows: installer Inno Setup 6 på byggemaskinen og kjør:

```powershell
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=0.4.1 packaging/desktop/windows.iss
```

`PrivilegesRequired=lowest` og `{localappdata}` sørger for installasjon for
gjeldende bruker. Ingen maskininnstillinger eller brannmurregler endres av
installasjonsprogrammet. CI verifiserer installasjon og avinstallasjon.
En separat test med en vanlig bruker uten administratorrettigheter kreves
fordi GitHub-runnere ikke tilsvarer en slik brukerkonto.

Mac: workflowen lager DMG med appen og norsk installasjonsveiledning. Ingen
systemomfattende `.pkg` brukes. Kopiering til `~/Applications` krever ikke sudo.
Mikrofonformål og norsk språk ligger i Info.plist; Qt håndterer tillatelsen før
lydopptaket starter. Lydnivå måles bare mens mikrofonstyring/kalibrering brukes.

## Signering før offentlig distribusjon

Workflowen lager testartefakter og publiserer ingen release automatisk.
Den benytter ikke utviklersertifikater eller kontohemmeligheter.

- Windows: signer appen og installasjonsprogrammet med utgiverens sertifikat og
  tidsstempel. Verifiser signaturen på sluttproduktet med `signtool verify /pa`.
- Mac: bygg med `MACOS_SIGN_IDENTITY` satt til utgiverens Developer ID Application.
  Spec-filen tar med mikrofonrettigheten. Signer diskbildet, send det til Apple
  med `xcrun notarytool submit ... --wait`, og heft ved godkjenningen med
  `xcrun stapler staple`. Verifiser både app og diskbilde med `codesign`,
  `stapler validate` og Gatekeeper på en separat Mac.
- Kontroller tredjepartslisenser og medfølgende biblioteker for hvert bygg.
  `dependencies.json` dokumenterer installerte pakker; `TREDJEPART.txt` gir lenker.
  Dette er ikke en erstatning for fullstendige lisensfiler ved offentlig release.

## Manuell akseptansetest på faktiske maskiner

Gjennomfør på Windows og både Apple Silicon og Intel før en stabil release.
Noter OS-versjon, maskinarkitektur, appversjon og resultat for hvert punkt.

1. Installer, start, oppgrader og avinstaller som vanlig bruker uten
   administratorpassord. Verifiser at avinstallasjon beholder brukerdata.
2. Åpne/lagre manus med æ, ø og å, mellomrom og lange filnavn. Avvis overskriving,
   avbryt filvalg og forsøk å lagre til en mappe uten skrivetilgang.
3. Start appen igjen og kontroller manus, innstillinger og norsk språk.
4. Test kamerastripe, flytende vindu, gjennomsiktighet, fokus og tastatur.
5. Test flere skjermer, ulik skalering, frakobling av valgt skjerm og Mac Spaces.
6. Tillat og avslå mikrofontilgang. Test uten mikrofon, med USB/Bluetooth og
   etter endring av inngangsenhet. Test kalibrering og V-tasten.
7. Kontroller pause/fortsett, hastighet, seksjoner, nedtelling og speilvisning.
8. Kontroller oppførsel under videomøte og skjermdeling. Del ett vindu hvis
   manuset ikke skal være synlig. Test fullskjerm separat.
9. Kjør uten nettverk; grunnfunksjonene skal fungere. Test fjernkontroll separat
   dersom den skal brukes, inkludert avslått nettverkstilgang/brannmur.

Automatiske tester dekker logikk og grensesnitt med offscreen-Qt; de beviser
ikke vindusplassering, reell lyd, OS-tillatelser, signering eller brukeropplevelse.

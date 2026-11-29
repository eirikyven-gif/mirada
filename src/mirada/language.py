"""Bokmål translations for Qt's built-in desktop dialogs.

Qt does not ship qtbase_nb.qm in all distributions. Keep these translations
with the app so the core dialogs do not depend on the operating system language.
"""
from PySide6.QtCore import QLocale, QTranslator

TEXT = {
    "OK": "OK", "Cancel": "Avbryt", "&Cancel": "&Avbryt", "Save": "Lagre", "&Save": "&Lagre",
    "Open": "Åpne", "&Open": "&Åpne", "Close": "Lukk", "&Close": "&Lukk",
    "Yes": "Ja", "&Yes": "&Ja", "No": "Nei", "&No": "&Nei",
    "Apply": "Bruk", "&Apply": "&Bruk", "Reset": "Tilbakestill", "Help": "Hjelp",
    "Look in:": "Se i:", "File &name:": "Fil&navn:", "Files of type:": "Filtype:",
    "File name:": "Filnavn:", "Directory:": "Mappe:", "&File name:": "&Filnavn:",
    "&Look in:": "&Se i:", "&Files of type:": "&Filtype:", "&Directory:": "&Mappe:",
    "Back": "Tilbake", "Forward": "Fremover", "Parent Directory": "Overordnet mappe",
    "Create New Folder": "Opprett mappe", "List View": "Listevisning", "Detail View": "Detaljvisning",
    "Show ": "Vis ", "All Files (*)": "Alle filer (*)", "New Folder": "Ny mappe",
    "&Rename": "&Gi nytt navn", "&Delete": "&Slett", "Show &hidden files": "Vis &skjulte filer",
    "&New Folder": "&Ny mappe", "Name": "Navn", "Size": "Størrelse", "Type": "Type",
    "Date Modified": "Endret", "Computer": "Datamaskin", "Recent Places": "Nylige steder",
    "Choose a color": "Velg en farge", "Select Color": "Velg farge",
    "&Basic colors": "&Grunnfarger", "&Custom colors": "&Egendefinerte farger",
    "&Define Custom Colors >>": "&Definer egendefinerte farger >>", "&Add to Custom Colors": "&Legg til farge",
    "&Pick Screen Color": "&Hent farge fra skjermen", "Hu&e:": "&Fargetone:",
    "&Sat:": "&Metning:", "&Val:": "&Lysstyrke:", "&Red:": "&Rød:", "&Green:": "&Grønn:",
    "Bl&ue:": "&Blå:", "A&lpha channel:": "&Alfakanal:", "&HTML:": "&HTML:",
    "&Undo": "&Angre", "&Redo": "&Gjør om", "Cu&t": "Klipp &ut", "&Copy": "&Kopier",
    "&Paste": "&Lim inn", "Delete": "Slett", "Select All": "Merk alt", "Select &All": "Merk &alt",
    "Undo": "Angre", "Redo": "Gjør om", "Cut": "Klipp ut", "Copy": "Kopier", "Paste": "Lim inn",
    "%1 already exists.\nDo you want to replace it?": "%1 finnes allerede.\nVil du erstatte filen?",
    "Confirm Save As": "Bekreft lagring", "File not found": "Filen finnes ikke",
    "%1\nFile not found.\nPlease verify the correct file name was given.":
        "%1\nFilen finnes ikke.\nKontroller filnavnet.",
}


class NorwegianTranslator(QTranslator):
    def isEmpty(self):
        return False

    def translate(self, context, sourceText, disambiguation=None, n=-1):
        return TEXT.get(sourceText, "")


def install_language(app):
    QLocale.setDefault(QLocale("nb_NO"))
    translator = NorwegianTranslator(app)
    app.installTranslator(translator)
    return translator

"""Erreur dont le message existe en français et en anglais."""


class BilingualError(ValueError):
    """Une ValueError avec deux messages : error.fr et error.en.

    str(error) donne le français. L'interface choisit selon la langue.
    """

    def __init__(self, fr, en):
        super().__init__(fr)
        self.fr = fr
        self.en = en

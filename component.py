from tkinter import *
from app import remove_folder

class Component(LabelFrame):
    def __init__(self, parent, name_folder):
        super().__init__(parent)
        self.name_folder = name_folder
        self.parent = parent        
        

        t1 = Label(self.parent, text=self.name_folder)
        b1 = Button(self, text="Supprimer")
        
        t1.pack()
        b1.pack()


    def remove_folder(self):
        remove_folder(self.name_folder)

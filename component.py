from tkinter import *
from app import read_folder_list, remove_folder

class Component(LabelFrame):
    def __init__(self, parent, name_folder):
        super().__init__(parent)
        self.name_folder = name_folder
        self.parent = parent

        frame = Frame(self.parent)
        Label(frame, text=self.name_folder).grid(row=0, column=0, ipadx=100)
        Button(frame, text="Retirer").grid(row=2, column=1, ipadx=50)
        #read_folder_list()

    def remove_folder(self):
        remove_folder(self.name_folder)
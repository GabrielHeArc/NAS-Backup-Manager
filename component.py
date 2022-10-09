from tkinter import *
from app import read_folder_list, remove_folder

class Component(LabelFrame):
    def __init__(self, parent, name_folder, row):
        super().__init__(parent)
        self.name_folder = name_folder
        self.parent = parent
        self.row = row

        
        checkbox = Checkbutton(parent)
        checkbox.grid(row=row, column=0, padx=30)

        label = Label(parent, text=self.name_folder)
        label.grid(row=row, column=1, padx=30)

        # label.pack()
        button = Button(parent, text="Retirer")
        button.grid(row=row, column=2, padx=30)

        
        # button.pack()#read_folder_list()

    def remove_folder(self):
        remove_folder(self.name_folder)
from tkinter import *

from app import read_folder_list
from component import Component


class GUI:
    def __init__(self, master) -> None:
        print("init")
        self.master = master
        label = Label(master, text="Nom du dossier à ajouter")
        label.grid(row=0, column=0)

        add_folder_text = Text(master, bg="white", height=1, width=12)
        add_folder_text.grid(row=0, column=1, padx=30, pady=12)

        add_folder_button = Button(master, text="Ajouter", command=lambda: self.add_folder(
            add_folder_text.get("1.0", END)))
        add_folder_button.grid(row=0, column=2)

        self.add_components()

    def add_folder(self, name_folder):    
        with open("config.txt", "r+") as f:
            d = f.readlines()
            if name_folder not in d:                
                f.write(name_folder)
            else:
                print("already in")


    def read_folder_list(self):
        with open("config.txt", "r") as f:
            d = f.readlines()
            lists_folder = []
            for i in d:
                lists_folder.append(i)
        return lists_folder

    def add_components(self):
        for widget in self.master.winfo_children():
            widget.destroy()
        list_folder = self.read_folder_list()        
        x = 1
        for name_folder in list_folder:
            Component(self.master, name_folder, x)
            x += 1


def main():
    root = Tk()
    root.title("Backup Manager")  # We will make the title of our app
    root.geometry("700x700")  # Geometry of the window
    GUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
from cgitb import text
from tkinter import END, Button, Entry, Frame, Label, Listbox, Text, Tk
from turtle import bgcolor, width
# from app import add_folder, read_folder_list, remove_folder
from component import Component


class Interface:
    def __init__(self) -> None:
        root = Tk()
        root.title("Backup Manager")  # We will make the title of our app
        root.geometry("700x700")  # Geometry of the window

        label = Label(root, text="Nom du dossier à ajouter")
        label.grid(row=0, column=0)

        add_folder_text = Text(root, bg="white", height=1, width=12)
        add_folder_text.grid(row=0, column=1, padx=30, pady=12)

        add_folder_button = Button(root, text="Ajouter", command=lambda: add_folder(
            add_folder_text.get("1.0", END)))
        add_folder_button.grid(row=0, column=2)


        with open("config.txt", "r") as f:
                d = f.readlines()

                lists_folder = []

                for i in d:
                    lists_folder.append(i)
        # list_folders = self.read_folder_list()
        x = 1
        for name_folder in lists_folder:
            c = Component(root, name_folder, x)
            x += 1

        # self.clock()
        root.mainloop()

        def clock():
            # read_folder_list()
            root.after(1000, clock)

        def add_folder(name_folder):
            print(name_folder)
            # add folder in file
            # with open("config.txt", "a+") as f:
            #     f.write(name_folder)
            with open("config.txt", "r+") as f:
                d = f.readlines()
                if name_folder not in d:
                    print("OK")
                    f.write(name_folder)
                else:
                    print("already in")

        def remove_folder(name_folder):
            with open("config.txt", "r+") as f:
                d = f.readlines()
                f.seek(0)
                for i in d:
                    if i != name_folder:
                        f.write(i)
                f.truncate()


        def read_folder_list():
            with open("config.txt", "r") as f:
                d = f.readlines()

                lists_folder = []

                for i in d:
                    lists_folder.append(i)

            return lists_folder


if __name__ == '__main__':
    i = Interface()

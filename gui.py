from tkinter import END, Button, Listbox, Text, Tk
from app import add_folder, remove_folder
from component import Component

root = Tk()
root.title("Backup Manager")  # We will make the title of our app
root.geometry("700x700")  # Geometry of the window

add_folder_text = Text(root, bg="white", height=1, width=15).grid(row=0, column=0)

add_folder_button = Button(root, text="Ajouter", command=lambda: add_folder(add_folder_text.get("1.0", END))).grid(row=0, column=1)
#add_folder_text.pack()
#add_folder_button.pack()

list = Listbox(root, bg="white", height=1, width=15).grid(row=1, column=0)


c = Component(list, "dossier1").grid(row=2, column=2)
c = Component(list, "dossier2").grid(row=3, column=2)

root.mainloop()
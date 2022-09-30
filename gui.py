

from tkinter import END, Button, Text, Tk

from app import add_folder, remove_folder
from component import Component

root = Tk()
root.title("Backup Manager")  # We will make the title of our app
root.geometry("700x700")  # Geometry of the window

add_folder_text = Text(root, bg="white", height=1, width=15)

add_folder_button = Button(root, text="Ajouter", command=lambda: add_folder(add_folder_text.get("1.0", END)))
add_folder_text.pack()
add_folder_button.pack()

c = Component(root, "AAA")
c.pack()



root.mainloop()

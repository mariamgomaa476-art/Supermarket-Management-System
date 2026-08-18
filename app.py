import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

class Database:
    def __init__(self, name='supermarket.db'):
        self.conn=sqlite3.connect(name)
        self.conn.execute('''CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,category TEXT NOT NULL,price REAL NOT NULL,quantity INTEGER NOT NULL)''')
        self.conn.execute('''CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER,quantity INTEGER,total REAL,sold_at TEXT)''')
        self.conn.commit()
        if self.conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]==0:
            self.conn.executemany('INSERT INTO products(name,category,price,quantity) VALUES(?,?,?,?)', [('Milk','Dairy',35,25),('Bread','Bakery',20,40),('Rice','Grocery',65,30),('Coffee','Beverages',120,15)])
            self.conn.commit()
    def products(self): return self.conn.execute('SELECT id,name,category,price,quantity FROM products ORDER BY id DESC').fetchall()
    def add(self,p): self.conn.execute('INSERT INTO products(name,category,price,quantity) VALUES(?,?,?,?)',(p.name,p.category,p.price,p.quantity)); self.conn.commit()
    def update(self,i,p): self.conn.execute('UPDATE products SET name=?,category=?,price=?,quantity=? WHERE id=?',(p.name,p.category,p.price,p.quantity,i)); self.conn.commit()
    def delete(self,i): self.conn.execute('DELETE FROM products WHERE id=?',(i,)); self.conn.commit()
    def sell(self,i,q):
        row=self.conn.execute('SELECT name,price,quantity FROM products WHERE id=?',(i,)).fetchone()
        if not row: raise ValueError('Product not found')
        name,price,stock=row
        if q<=0: raise ValueError('Quantity must be greater than zero')
        if q>stock: raise ValueError(f'Not enough stock. Available: {stock}')
        total=price*q
        self.conn.execute('UPDATE products SET quantity=quantity-? WHERE id=?',(q,i))
        self.conn.execute('INSERT INTO sales(product_id,quantity,total,sold_at) VALUES(?,?,?,?)',(i,q,total,datetime.now().isoformat(timespec='seconds')))
        self.conn.commit(); return name,total
    def close(self): self.conn.close()

class Product:
    def __init__(self,name,category,price,quantity): self.name=name; self.category=category; self.price=price; self.quantity=quantity

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('Supermarket Management System'); self.geometry('900x600'); self.db=Database(); self.selected=None
        self.name=tk.StringVar(); self.category=tk.StringVar(); self.price=tk.StringVar(); self.quantity=tk.StringVar(); self.sale_qty=tk.StringVar(value='1')
        self.build(); self.refresh(); self.protocol('WM_DELETE_WINDOW',self.close)
    def build(self):
        header=tk.Frame(self,bg='#243b53',height=75); header.pack(fill='x')
        tk.Label(header,text='Supermarket Management System',bg='#243b53',fg='white',font=('Segoe UI',20,'bold')).pack(anchor='w',padx=25,pady=(12,0))
        tk.Label(header,text='Python • OOP • SQLite • Tkinter',bg='#243b53',fg='#d9e2ec').pack(anchor='w',padx=27)
        form=tk.LabelFrame(self,text=' Product Management ',padx=12,pady=10); form.pack(fill='x',padx=20,pady=15)
        for col,(label,var) in enumerate([('Name',self.name),('Category',self.category),('Price',self.price),('Quantity',self.quantity)]):
            tk.Label(form,text=label).grid(row=0,column=col,padx=6,sticky='w'); ttk.Entry(form,textvariable=var,width=20).grid(row=1,column=col,padx=6,pady=5)
        for text,cmd in [('Add Product',self.add),('Update Selected',self.update),('Delete Selected',self.delete),('Clear',self.clear)]: ttk.Button(form,text=text,command=cmd).grid(row=2,column=['Add Product','Update Selected','Delete Selected','Clear'].index(text),padx=6,pady=5)
        sale=tk.Frame(self); sale.pack(fill='x',padx=20); tk.Label(sale,text='Sale quantity:').pack(side='left'); ttk.Entry(sale,textvariable=self.sale_qty,width=8).pack(side='left',padx=7); ttk.Button(sale,text='Sell Selected Product',command=self.sell).pack(side='left')
        frame=tk.Frame(self); frame.pack(fill='both',expand=True,padx=20,pady=15)
        self.tree=ttk.Treeview(frame,columns=('id','name','category','price','quantity'),show='headings')
        for c,h,w in [('id','ID',60),('name','Product',220),('category','Category',180),('price','Price',120),('quantity','Stock',100)]: self.tree.heading(c,text=h); self.tree.column(c,width=w,anchor='center')
        self.tree.pack(side='left',fill='both',expand=True); sb=ttk.Scrollbar(frame,command=self.tree.yview); sb.pack(side='right',fill='y'); self.tree.configure(yscrollcommand=sb.set); self.tree.bind('<<TreeviewSelect>>',self.select)
    def form(self):
        if not self.name.get().strip() or not self.category.get().strip(): raise ValueError('Name and category are required')
        try: p=Product(self.name.get().strip(),self.category.get().strip(),float(self.price.get()),int(self.quantity.get()))
        except ValueError: raise ValueError('Price must be a number and quantity an integer')
        if p.price<0 or p.quantity<0: raise ValueError('Price and quantity cannot be negative')
        return p
    def add(self):
        try: self.db.add(self.form()); self.refresh(); self.clear(); messagebox.showinfo('Success','Product added')
        except ValueError as e: messagebox.showerror('Invalid data',str(e))
    def update(self):
        if self.selected is None: return messagebox.showwarning('Select','Select a product first')
        try: self.db.update(self.selected,self.form()); self.refresh(); self.clear()
        except ValueError as e: messagebox.showerror('Invalid data',str(e))
    def delete(self):
        if self.selected is None: return messagebox.showwarning('Select','Select a product first')
        if messagebox.askyesno('Confirm','Delete selected product?'): self.db.delete(self.selected); self.refresh(); self.clear()
    def sell(self):
        if self.selected is None: return messagebox.showwarning('Select','Select a product first')
        try: name,total=self.db.sell(self.selected,int(self.sale_qty.get())); self.refresh(); messagebox.showinfo('Sale completed',f'{name}\nTotal: {total:.2f}')
        except ValueError as e: messagebox.showerror('Sale error',str(e))
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for r in self.db.products(): self.tree.insert('','end',values=r)
    def select(self,_=None):
        s=self.tree.selection()
        if s:
            v=self.tree.item(s[0],'values'); self.selected=int(v[0]); self.name.set(v[1]); self.category.set(v[2]); self.price.set(v[3]); self.quantity.set(v[4])
    def clear(self): self.selected=None; self.name.set(''); self.category.set(''); self.price.set(''); self.quantity.set('')
    def close(self): self.db.close(); self.destroy()

if __name__=='__main__': App().mainloop()

"""Tk window controls and the game's persistent title bar."""
import sys
import tkinter as tk


class GameWindow:
    MIN_WIDTH = 1000
    MIN_HEIGHT = 700

    def __init__(self,root,title,icon,palette,on_close):
        self.root=root
        self.native=False
        self.maximized=False
        self.minimized=False
        self.drag_start=None
        self.resize_start=None
        self.restore_geometry=None
        background,panel,ink,text,muted,gold=palette
        self.holder=tk.Frame(root,bg=panel,padx=1,pady=1)
        self.holder.pack(fill='both',expand=True)
        self.bar=tk.Frame(self.holder,bg=ink)
        self.bar.pack(fill='x')
        tk.Frame(self.bar,bg=gold,width=4).pack(side='left',fill='y')
        self.icon=icon.subsample(5)
        icon_label=tk.Label(self.bar,bg=ink,image=self.icon)
        icon_label.pack(side='left',padx=(9,6))
        title_label=tk.Label(self.bar,text=title,bg=ink,fg=text,font=('Segoe UI',11,'bold'))
        title_label.pack(side='left',pady=3)
        controls=[]
        for caption,command,hover in (('×',on_close,'#913f45'),('□',self.toggle_maximize,panel),
                                      ('−',self.minimize,panel)):
            button=tk.Button(self.bar,text=caption,command=command,bg=ink,fg=text,activebackground=hover,
                             activeforeground=text,font=('Segoe UI',11),relief='flat',bd=0,pady=1,width=3,
                             takefocus=False,cursor='hand2')
            button.pack(side='right',fill='y',padx=1)
            controls.append(button)
            if caption=='□':
                self.max_button=button
        old_height=max(title_label.winfo_reqheight()+6,icon_label.winfo_reqheight(),
                       *(button.winfo_reqheight() for button in controls))
        height=round(old_height/2)
        self.bar.configure(height=height)
        self.bar.pack_propagate(False)
        font_size=-max(7,int(height*.70))
        title_label.configure(font=('Segoe UI',font_size,'bold'),bd=0,pady=0)
        title_label.pack_configure(pady=0)
        shrink=max(1,(max(icon.width(),icon.height())+height-3)//(height-2))
        self.icon=icon.subsample(shrink)
        icon_label.configure(image=self.icon,bd=0,pady=0)
        for button in controls:
            button.configure(font=('Segoe UI',font_size),pady=0,highlightthickness=0,width=4)
        for widget in (self.bar,title_label,icon_label):
            widget.bind('<ButtonPress-1>',self.start_drag)
            widget.bind('<B1-Motion>',self.drag)
            widget.bind('<Double-Button-1>',lambda _event:self.toggle_maximize())
        self.content=tk.Frame(self.holder,bg=background)
        self.content.pack(fill='both',expand=True)
        self.grip=tk.Label(self.holder,text='◢',bg=ink,fg=muted,font=('Segoe UI',9),cursor='size_nw_se' if sys.platform=='win32' else 'bottom_right_corner')
        self.grip.place(relx=1,rely=1,anchor='se')
        self.grip.bind('<ButtonPress-1>',self.start_resize)
        self.grip.bind('<B1-Motion>',self.resize)
        root.bind('<Map>',self.restore_from_minimize,add='+')
        root.bind('<F11>',lambda _event:(self.toggle_maximize(),'break')[1],add='+')
        root.bind('<F10>',lambda _event:(self.toggle_native(),'break')[1],add='+')
        root.bind('<Alt-F4>',lambda _event:(on_close(),'break')[1],add='+')
        root.protocol('WM_DELETE_WINDOW',on_close)
        self.apply_frame()

    def apply_frame(self,remap=False):
        if remap:
            self.root.withdraw()
        self.root.overrideredirect(not self.native)
        if remap:
            self.root.deiconify()
        if not self.native and sys.platform=='win32':
            self.root.after_idle(self.keep_taskbar_entry)

    def keep_taskbar_entry(self):
        if self.native or self.minimized or not self.root.winfo_exists():
            return
        # Keep the custom-framed window represented on the Windows taskbar.
        try:
            import ctypes
            from ctypes import wintypes
            user=ctypes.windll.user32
            ancestor=user.GetAncestor
            ancestor.argtypes=[wintypes.HWND,wintypes.UINT]
            ancestor.restype=wintypes.HWND
            get_style=user.GetWindowLongW
            get_style.argtypes=[wintypes.HWND,ctypes.c_int]
            get_style.restype=ctypes.c_long
            set_style=user.SetWindowLongW
            set_style.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long]
            set_style.restype=ctypes.c_long
            hwnd=ancestor(self.root.winfo_id(),2)
            if hwnd:
                style=get_style(hwnd,-20)
                set_style(hwnd,-20,(style|0x00040000)&~0x00000080)
        except (AttributeError,OSError,tk.TclError):
            pass

    def toggle_native(self):
        if self.maximized:
            self.toggle_maximize()
        self.native=not self.native
        if self.native:
            self.bar.pack_forget()
            self.grip.place_forget()
        else:
            self.bar.pack(fill='x',before=self.content)
            self.grip.place(relx=1,rely=1,anchor='se')
            self.grip.lift()
        self.apply_frame(remap=True)

    def start_drag(self,event):
        if not self.maximized:
            self.drag_start=(event.x_root-self.root.winfo_x(),event.y_root-self.root.winfo_y())

    def drag(self,event):
        if self.maximized or self.drag_start is None:
            return
        x=event.x_root-self.drag_start[0]
        y=event.y_root-self.drag_start[1]
        self.position(self.root.winfo_width(),self.root.winfo_height(),x,y)

    def start_resize(self,event):
        self.resize_start=(event.x_root,event.y_root,self.root.winfo_width(),self.root.winfo_height())

    def resize(self,event):
        if self.maximized or self.resize_start is None:
            return
        x,y,width,height=self.resize_start
        self.root.geometry(f'{max(self.MIN_WIDTH,width+event.x_root-x)}x{max(self.MIN_HEIGHT,height+event.y_root-y)}')

    def position(self,width,height,x,y):
        # Tk's negative geometry offsets are relative to the right/bottom edge.
        offset_x=f'+{x}' if x>=0 else f'-{self.root.winfo_screenwidth()-width-x}'
        offset_y=f'+{y}' if y>=0 else f'-{self.root.winfo_screenheight()-height-y}'
        self.root.geometry(f'{width}x{height}{offset_x}{offset_y}')

    def work_area(self):
        if sys.platform=='win32':
            try:
                import ctypes
                from ctypes import wintypes

                class MonitorInfo(ctypes.Structure):
                    _fields_=[('size',wintypes.DWORD),('monitor',wintypes.RECT),
                              ('work',wintypes.RECT),('flags',wintypes.DWORD)]

                user=ctypes.windll.user32
                monitor_from_window=user.MonitorFromWindow
                monitor_from_window.argtypes=[wintypes.HWND,wintypes.DWORD]
                monitor_from_window.restype=wintypes.HANDLE
                get_info=user.GetMonitorInfoW
                get_info.argtypes=[wintypes.HANDLE,ctypes.POINTER(MonitorInfo)]
                get_info.restype=wintypes.BOOL
                monitor=monitor_from_window(self.root.winfo_id(),2)
                info=MonitorInfo()
                info.size=ctypes.sizeof(info)
                if monitor and get_info(monitor,ctypes.byref(info)):
                    work=info.work
                    return work.left,work.top,work.right-work.left,work.bottom-work.top
            except (AttributeError,OSError):
                pass
        return 0,0,self.root.winfo_screenwidth(),self.root.winfo_screenheight()

    def toggle_maximize(self):
        if self.maximized:
            self.maximized=False
            self.root.geometry(self.restore_geometry)
            self.max_button.config(text='□')
            if not self.native:
                self.grip.place(relx=1,rely=1,anchor='se')
        else:
            self.restore_geometry=self.root.geometry()
            self.maximized=True
            self.grip.place_forget()
            x,y,width,height=self.work_area()
            self.position(width,height,x,y)
            self.max_button.config(text='❐')

    def minimize(self):
        if not self.native:
            self.root.withdraw()
            self.root.overrideredirect(False)
            self.root.deiconify()
            self.root.update_idletasks()
        try:
            self.root.iconify()
            self.minimized=not self.native
        except tk.TclError:
            self.apply_frame(remap=True)

    def restore_from_minimize(self,event):
        if event.widget is self.root and self.minimized:
            self.minimized=False
            self.root.after_idle(self.apply_frame,True)

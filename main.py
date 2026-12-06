"""Рубежи корон — автономная пошаговая стратегия."""
import tkinter as tk
from tkinter import messagebox, simpledialog
from datetime import datetime
from types import SimpleNamespace
import math
from secrets import randbits
import os
import sys
from pathlib import Path
from engine import Game,MAP_SIZES,NATIONS,TERRAIN,TROOPS,TECHS,BUILDINGS,distance,vision_area,DIFFICULTIES,TACTICAL_MARKERS,PASS_ROUNDS,CAPITAL_ROUNDS,CAPITAL_WAVES,TECH_BRANCHES,CONTROL_POINTS,CAMPAIGN_ACT,CAMPAIGN_ORDER,CAMPAIGN_MISSIONS
from handbook import find_articles
from window_ui import GameWindow
BG='#08161b'; PANEL='#10292e'; TEXT='#f1f7f3'; MUTED='#acc5be'; GOLD='#edc178'
CARD='#183940'; INK='#0b2227'
BLUE='#a6d8e8'; GREEN='#b9d99f'; RED='#ff9d8a'
HEX_WIDTH=math.sqrt(3)
HEX_POINTS=tuple((math.cos(math.radians(60*i-30)), math.sin(math.radians(60*i-30))) for i in range(6))
PALETTE={
    'grass': ('#7b9468','#3e5140'), 'forest': ('#426e59','#2b4038'),
    'hill': ('#ad9267','#514637'), 'water': ('#28596c','#244153'),
    'mountain': ('#687782','#414d59'),
}
TITLE='Рубежи корон'
VERSION='2.0.4'
RELEASES=(
    (VERSION,'Первый акт кампании','Пять заданий для одного или двух игроков, исправлено удаление сохранения.'),
    ('2.0.3','Обычная партия','Контрольные точки, сроки для всей очереди и подсказки боя и лечения.'),
    ('2.0.2','Управление очередями','Активные заказы можно менять. Горный рудник, новая панель сценариев и более низкая шапка.'),
    ('2.0.1','История версий','В главном меню появилась вкладка с краткими изменениями.'),
    ('2.0','Рубежи корон','Игровая рамка, обновлённое меню и быстрый возврат к партии.'),
    ('1.9','Производство и наука','Очереди заказов, резерв отрядов, дерево из 23 технологий. Графика снова на Tkinter.'),
    ('1.8.1','Исправления','Автосохранение итогов боя, точные границы гексов, проверка сейвов.'),
    ('1.8','Графика карты','Фактуры местности на Pygame и подсветка действий.'),
    ('1.7','Сюжетная кампания','Две связанные главы с выбором помощи и отдельным сохранением.'),
    ('1.6.1','Компактный интерфейс','Карточки F6, заказы в две колонки и прокрутка без полос.'),
    ('1.6','Штурм столицы','Передача золота союзнику и сценарий «Освободить столицу».'),
    ('1.5','Командная тактика','Общие метки, карта команды F7 и сценарий «Удержать перевал».'),
    ('1.4','Новые материки','Неровные берега, разные старты, командные боты и экран города.'),
    ('1.3','Панели и маршруты','Меню поверх карты, карточки F2 и приказы на несколько ходов.'),
    ('1.2','Развитие ботов','Боты основывают города. F6 показывает задачи перед концом хода.'),
    ('1.1','Основание городов','Прогноз для поселенца, рыбацкие пристани и более быстрая разведка.'),
    ('1.0.1','Продовольствие','Расход на рост и дефицит еды показаны отдельно.'),
    ('1.0','Первый полный выпуск','Расширены исследования, правила боя и настройки партии.'),
    ('0.8','Старт партии','Обновлены стартовая экономика, разведка и содержание войск.'),
    ('0.7','Экономика державы','Появились разбор доходов, прогноз казны и журнал расходов.'),
    ('0.6','События хода','Журнал, предпросмотр маршрута и приказ ожидания.'),
    ('0.5','Обзор державы','Списки городов и отрядов, переход к ним на карте, прогноз боя.'),
    ('0.4','Справка и сохранения','База знаний с поиском и выбор слота сохранения.'),
    ('0.3','Мини-карта','Новый размер карты и быстрый возврат к столице.'),
    ('0.2','Прогресс заказов','Производство и исследования сохраняют прогресс при переключении.'),
    ('0.1','Первая сборка','Гексагональная карта, города, исследования и пошаговые бои.'),
)
SAVE = Path(__file__).resolve().parent / 'saves'
ASSETS = Path(__file__).resolve().parent
CAMPAIGN_SAVE='campaign.json'
SAVE_SLOTS = (
    (CAMPAIGN_SAVE,'Кампания · Рубеж'),
    ('save.json', 'Быстрое сохранение'),
    ('auto.json', 'Автосохранение'),
    *((f'slot_{index}.json', f'Слот {index}') for index in range(1, 7)),
)

class App:
    def __init__(self):
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('test_civ.desktop')
        self.root=tk.Tk()
        self.root.title('test_civ')
        self.root.geometry('1280x850')
        self.root.minsize(1000,700)
        self.root.configure(bg=BG)
        self.app_icon=tk.PhotoImage(file=ASSETS/'test_civ.png')
        self.root.iconphoto(True,self.app_icon)
        if sys.platform=='win32':
            self.root.iconbitmap(default=str(ASSETS/'test_civ.ico'))
        self.font='Segoe UI'; self.game=None; self.selected=None; self.radius=24; self.pan=[24,28]; self.busy=False; self.announced=False
        self.modal=None
        self.save_notice_job=None
        self.window=GameWindow(self.root,TITLE,self.app_icon,(BG,PANEL,INK,TEXT,MUTED,GOLD),self.close_game)
        self.content=self.window.content
        for key,callback in (('<F1>',self.help),('<F5>',self.save),('<F9>',self.saves),('<F8>',self.restore_auto),
                             ('<space>',self.end),('<Escape>',self.clear),('<Tab>',self.next_unit),('<Home>',self.focus_capital),('<F2>',self.empire),('<F3>',self.journal),('<F4>',self.economy),('<F6>',self.turn_review),('<F7>',self.team_board)):
            self.root.bind(key,lambda event,callback=callback:self.game_key(event,callback))
        self.placement=None
        self.root.bind('<MouseWheel>',self.scroll_sidebar)
        self.root.bind('<Button-4>',self.scroll_sidebar)
        self.root.bind('<Button-5>',self.scroll_sidebar)
        self.root.bind('<Prior>',lambda event:self.scroll_page(event,-1))
        self.root.bind('<Next>',lambda event:self.scroll_page(event,1))
        self.root.bind('<FocusIn>',self.reveal_focused_control,add='+')
        self.root.after(1000,self.tick)
        self.menu(); self.root.mainloop()

    def button(self,parent,text,command,accent=False):
        b=tk.Button(parent,text=text,command=command,font=(self.font,10,'bold' if accent else 'normal'),bg=GOLD if accent else CARD,fg=BG if accent else TEXT,activebackground='#e4b970' if accent else '#24535a',activeforeground=BG if accent else TEXT,relief='flat',bd=0,highlightthickness=0,padx=10,pady=5,cursor='hand2',wraplength=242)
        b.pack(fill='x',padx=16,pady=4); return b

    def label(self,parent,text,size=11,color=TEXT,bold=False):
        w=tk.Label(parent,text=text,font=(self.font,size,'bold' if bold else 'normal'),fg=color,bg=parent.cget('bg'),justify='left',anchor='w',wraplength=264)
        w.pack(fill='x',padx=16,pady=3); return w

    def wipe(self):
        for child in self.content.winfo_children(): child.destroy()

    def menu(self):
        self.wipe()
        self.busy=False
        layout=tk.Frame(self.content,bg=BG)
        layout.place(relx=.5,rely=.5,anchor='center')
        intro=tk.Frame(layout,bg=PANEL,width=328,height=484,highlightbackground='#386765',highlightthickness=1)
        intro.grid(row=0,column=0,sticky='nsew',padx=(0,16))
        intro.pack_propagate(False)
        self.menu_landscape(intro)
        tk.Label(intro,text=TITLE,font=(self.font,30,'bold'),bg=PANEL,fg=TEXT).pack(anchor='w',padx=16,pady=(4,0))
        latest=self.latest_save()
        if latest:
            name,game=latest
            self.button(intro,f'Продолжить · раунд {game.turn}',lambda:self.load(name),True)
        self.button(intro,'Кампания и сценарии',self.campaign_menu,not latest)
        links=tk.Frame(intro,bg=PANEL)
        links.pack(fill='x',padx=16,pady=(3,0))
        for caption,callback in (('Сохранения',self.saves),('База знаний',self.help)):
            link=tk.Button(links,text=caption,command=callback,bg=INK,fg=MUTED,relief='flat',
                           activebackground=CARD,activeforeground=TEXT,cursor='hand2',pady=5)
            link.pack(side='left',expand=True,fill='x',padx=(0,5))
        tk.Label(intro,text=VERSION,font=(self.font,9),bg=PANEL,fg=MUTED).pack(anchor='w',padx=16,pady=6)
        side=tk.Frame(layout,bg=PANEL,highlightbackground=CARD,highlightthickness=1)
        side.grid(row=0,column=1,sticky='nsew')
        tabs=tk.Frame(side,bg=INK)
        tabs.pack(fill='x',padx=8,pady=(8,2))
        stack=tk.Frame(side,bg=PANEL)
        stack.pack(fill='both',expand=True)
        stack.rowconfigure(0,weight=1)
        stack.columnconfigure(0,weight=1)
        settings=tk.Frame(stack,bg=PANEL)
        history=tk.Frame(stack,bg=PANEL)
        for page in (settings,history):
            page.grid(row=0,column=0,sticky='nsew')
        self.menu_tab=tk.StringVar(side,value='new')

        def switch():
            (history if self.menu_tab.get()=='history' else settings).tkraise()

        for key,label in (('new','Новая партия'),('history','История версий')):
            tk.Radiobutton(tabs,text=label,variable=self.menu_tab,value=key,command=switch,
                           indicatoron=False,bg=INK,fg=MUTED,selectcolor=CARD,activebackground=CARD,
                           activeforeground=TEXT,relief='flat',font=(self.font,10,'bold'),
                           padx=10,pady=6,cursor='hand2').pack(side='left',fill='x',expand=True,padx=2)
        self.release_history(history)
        switch()
        self.mode=tk.IntVar(value=2)
        self.map_size=tk.IntVar(value=1)
        self.choice_group(settings,'Режим',self.mode,((1,'Один игрок'),(2,'Вдвоём')))
        self.bots=tk.IntVar(value=2)
        self.limit=tk.IntVar(value=180)
        self.seconds=tk.IntVar(value=0)
        bot_row=self.choice_group(settings,'Количество ботов',self.bots,((1,'1'),(2,'2'),(3,'3')))
        self.choice_group(settings,'Длительность, ходов',self.limit,((60,'60'),(120,'120'),(180,'180'),(300,'300')))
        self.choice_group(settings,'Время на ход',self.seconds,((0,'Без таймера'),(60,'1 мин'),(120,'2 мин')))
        self.label(settings,'Сложность каждого бота',10,MUTED,True)
        levels=tk.Frame(settings,bg=PANEL)
        levels.pack(fill='x',padx=17,pady=(0,6))
        self.levels=[tk.StringVar(value=DIFFICULTIES[level]) for level in (1,2,3)]
        level_buttons=[]
        for level in self.levels:
            button=tk.OptionMenu(levels,level,*DIFFICULTIES)
            button.config(bg=CARD,fg=TEXT,activebackground='#275258',activeforeground=TEXT,
                          relief='flat',highlightthickness=0,font=(self.font,9),width=10)
            button['menu'].config(bg=CARD,fg=TEXT,activebackground='#275258',activeforeground=TEXT)
            level_buttons.append(button)
        self.bot_team=tk.BooleanVar(value=True)
        team=tk.Checkbutton(settings,text='Боты в одной команде',variable=self.bot_team,bg=PANEL,fg=TEXT,
                            selectcolor=INK,activebackground=PANEL,activeforeground=TEXT,
                            font=(self.font,10),cursor='hand2')
        team.pack(anchor='w',padx=16,pady=(0,3))

        def adjust_bots(*args):
            two=self.mode.get()==2
            bot_row.winfo_children()[-1].config(state='disabled' if two else 'normal')
            if two and self.bots.get()>2:
                self.bots.set(2)
            for index,button in enumerate(level_buttons):
                button.pack_forget()
                if index<self.bots.get():
                    button.pack(side='left',fill='x',expand=True,padx=2)
            team.config(state='normal' if self.bots.get()>1 else 'disabled')
        self.mode.trace_add('write',adjust_bots)
        self.bots.trace_add('write',adjust_bots)
        adjust_bots()
        sizes=tuple((i,f'{width} × {height}') for i,(width,height) in enumerate(MAP_SIZES))
        self.choice_group(settings,'Размер карты',self.map_size,sizes)
        self.button(settings,'Начать партию',self.new,True).pack_configure(pady=(6,16))

    def release_history(self,parent):
        frame=self.scroll_area(parent)
        self.history_canvas=frame.master
        for index,(version,title,changes) in enumerate(RELEASES):
            card=tk.Frame(frame,bg=CARD if index==0 else INK)
            card.pack(fill='x',pady=3)
            stripe=tk.Frame(card,bg=GOLD if index==0 else '#386765',width=3)
            stripe.pack(side='left',fill='y')
            top=tk.Frame(card,bg=card.cget('bg'))
            top.pack(fill='x',padx=9,pady=(4,0))
            self.badge(top,version, GOLD if index==0 else BLUE)
            tk.Label(top,text=title,bg=card.cget('bg'),fg=TEXT,font=(self.font,10,'bold')).pack(side='left')
            self.label(card,changes,9,MUTED).config(wraplength=300)

    def menu_landscape(self,parent):
        canvas=tk.Canvas(parent,bg=INK,height=127,width=326,highlightthickness=0)
        canvas.pack(fill='x')
        canvas.create_oval(220,13,268,61,fill=GOLD,outline='')
        canvas.create_polygon(0,101,42,54,83,91,155,37,206,89,275,56,326,95,326,127,0,127,
                              fill='#1f4245',outline='')
        canvas.create_polygon(0,106,41,81,100,115,142,88,193,101,254,84,326,99,326,127,0,127,
                              fill='#2c5553',outline='')
        center=163
        baseline=106
        canvas.create_polygon(0,113,62,108,108,116,121,baseline,205,baseline,231,118,326,106,
                              326,127,0,127,fill='#0e2c32',outline='',tags='castle-ground')
        canvas.create_rectangle(center-28,77,center+28,baseline,fill=INK,outline='',tags='castle')
        for offset,tower_height in ((-29,24),(0,38),(29,24)):
            x=center+offset
            top=baseline-tower_height
            canvas.create_rectangle(x-8,top,x+8,baseline,fill=INK,outline='',tags='castle')
            for crenel in (-8,-1,6):
                canvas.create_rectangle(x+crenel,top-4,x+crenel+2,top,fill=INK,outline='',tags='castle')
        canvas.create_rectangle(center-1,52,center+1,69,fill=GOLD,outline='')
        canvas.create_polygon(center+1,52,center+17,56,center+1,61,fill=GOLD,outline='')

    def latest_save(self):
        candidates=[]
        for name,_label in SAVE_SLOTS:
            path=SAVE/name
            try:
                candidates.append((path.stat().st_mtime_ns,name))
            except OSError:
                continue
        for _mtime,name in sorted(candidates,reverse=True):
            try:
                game=Game.load(SAVE/name)
            except (OSError,ValueError):
                continue
            if game.winner is None or game.campaign is not None:
                return name,game
        return None

    def close_game(self):
        if self.game:
            try:
                self.write_save(CAMPAIGN_SAVE if self.game.campaign else 'auto.json')
            except OSError as exc:
                messagebox.showerror('Сохранение',str(exc),parent=self.root)
                return
        self.root.destroy()

    def choice_group(self,parent,title,variable,choices):
        self.label(parent,title,10,MUTED,True)
        row=tk.Frame(parent,bg=PANEL)
        row.pack(fill='x',padx=15,pady=(0,8))
        for value,label in choices:
            item=tk.Radiobutton(row,text=label,variable=variable,value=value,indicatoron=False,
                                bg=CARD,fg=TEXT,selectcolor='#526353',activebackground='#24535a',
                                activeforeground=TEXT,font=(self.font,10),relief='flat',bd=0,
                                padx=13,pady=7,cursor='hand2')
            item.pack(side='left',fill='x',expand=True,padx=2)

        return row

    def restore_auto(self):
        if self.busy: return
        name=CAMPAIGN_SAVE if self.game and self.game.campaign else 'auto.json'
        if not (SAVE/name).is_file():
            if name==CAMPAIGN_SAVE:
                self.open_campaign_start()
            else:
                messagebox.showinfo('Автосохранение','Автосохранения пока нет.',parent=self.root)
        elif not self.game or messagebox.askyesno('Вернуться к началу хода','Загрузить автосохранение? Действия после него будут отменены.',parent=self.root):
            self.load(name)

    def tick(self):
        try:
            g=self.game
            if g and g.timer and not self.busy and not self.root.tk.call('grab','current',self.root._w) and g.winner is None:
                g.seconds_left=max(0,getattr(g,'seconds_left',g.timer)-1)
                self.clock.config(text=f'{g.seconds_left//60}:{g.seconds_left%60:02}',fg=RED if g.seconds_left<=10 else BLUE)
                if g.seconds_left==0: self.end(timed=True)
        finally:
            self.root.after(1000,self.tick)

    def open_campaign_start(self):
        if self.active_dialog():
            self.modal.destroy()
        if self.game is None:
            self.menu()
        self.campaign_menu(missing=True)

    def campaign_menu(self,missing=False):
        win=self.dialog('Кампания и сценарии',710,610)
        if not win:
            return
        navigation=tk.Frame(win,bg=INK)
        navigation.pack(fill='x',padx=16,pady=(10,6))
        deck=tk.Frame(win,bg=PANEL)
        deck.pack(fill='both',expand=True)
        deck.columnconfigure(0,weight=1)
        deck.rowconfigure(0,weight=1)
        story=tk.Frame(deck,bg=PANEL)
        missions=tk.Frame(deck,bg=PANEL)
        for panel in (story,missions):
            panel.grid(row=0,column=0,sticky='nsew')
        section=tk.StringVar(win,value='story')

        def switch():
            (story if section.get()=='story' else missions).tkraise()
            self.modal.page_surface=story_list.master if section.get()=='story' else mission_list.master

        for value,title in (('story','Сюжетная кампания'),('missions','Отдельные сценарии')):
            tk.Radiobutton(navigation,text=title,variable=section,value=value,command=switch,
                           indicatoron=False,bg=INK,fg=TEXT,selectcolor=CARD,activebackground=CARD,
                           activeforeground=TEXT,relief='flat',padx=12,pady=6
                           ).pack(side='left',fill='x',expand=True,padx=3)
        footer=tk.Frame(story,bg=PANEL)
        footer.pack(side='bottom',fill='x')
        players=tk.IntVar(win,value=2)
        exists=(SAVE/CAMPAIGN_SAVE).is_file()

        def start():
            if (SAVE/CAMPAIGN_SAVE).is_file() and not messagebox.askyesno(
                    'Новая кампания','Заменить текущее автосохранение кампании?',parent=self.root):
                return
            win.destroy()
            self.game=Game.campaign_game(randbits(48),humans=players.get())
            self.start_game()
            self.team_board()

        if exists:
            self.button(footer,'Продолжить кампанию',lambda:self.load(CAMPAIGN_SAVE),True)
        self.choice_group(footer,'Состав новой кампании',players,((1,'Один игрок'),(2,'Два игрока')))
        self.button(footer,'Начать новую кампанию',start,not exists)
        story_list=self.scroll_area(story)
        self.label(story_list,'Акт I · '+CAMPAIGN_ACT,15,GOLD,True)
        if missing:
            self.label(story_list,'Сохранение отсутствует. Выберите состав и начните новую кампанию.',10,BLUE
                       ).config(wraplength=570)
        self.label(story_list,'Проложите путь к столице через перевал и лишите гарнизон снабжения.',10,TEXT
                   ).config(wraplength=570)
        for index,key in enumerate(CAMPAIGN_ORDER,1):
            self.label(story_list,f'{index}. {CAMPAIGN_MISSIONS[key][0]}',10,BLUE,True)
        mission_list=self.scroll_area(missions)

        def open_mission(scenario):
            win.destroy()
            self.pass_setup(scenario)

        self.label(mission_list,'Сценарии для двоих',13,GOLD,True)
        for key,title,brief in (
                ('pass','Удержать перевал',f'Защитите две крепости до конца {PASS_ROUNDS}-го раунда.'),
                ('capital','Освободить столицу',f'Захватите город и удержите три полных раунда. Лимит — {CAPITAL_ROUNDS}.')):
            card=tk.Frame(mission_list,bg=CARD)
            card.pack(fill='x',padx=16,pady=5)
            self.label(card,title,12,TEXT,True)
            self.label(card,brief,10,MUTED).config(wraplength=540)
            self.button(card,'Выбрать сложность ›',lambda key=key:open_mission(key))
        switch()

    def campaign_result(self,game):
        if self.game is not game or game.winner is None:
            return
        won=game.winner<game.humans
        chapter=game.campaign['chapter']
        last=chapter==len(CAMPAIGN_ORDER)-1
        title='Акт I завершён' if won and last else 'Задание выполнено' if won else 'Задание не пройдено'
        win=self.dialog(title,610,450)
        if win is None:
            self.announced=False
            return
        self.label(win,f'{chapter+1}/{len(CAMPAIGN_ORDER)} · {CAMPAIGN_MISSIONS[game.scenario][0]}',12,GOLD,True)
        endings={
            'recon':'Дозоры зажгли сигнальные огни. Теперь вы знаете, где войска Рубежа попробуют прорваться через горы.',
            'pass':'Крепости устояли. Путь открыт для обозов, которые снабдят армию перед вылазкой.',
            'convoy':'Обоз добрался до склада. Пока союзники разгружают припасы, ударьте по складам гарнизона.',
            'depot':'Вражеские склады взяты. Перед штурмом столицы выберите подкрепление или золото для найма.',
            'capital':'Столица выдержала ответный удар. Перевал открыт, и караваны снова идут по дороге.',
        }
        failures={
            'convoy_lost':'Все обозы потеряны.',
            'pass_lost':'Одна из крепостей пала.',
            'team_lost':'Союз потерял все города.',
            'mission_timeout':'Истёк лимит раундов.',
            'capital_timeout':'Не удалось удержать столицу до конца срока.',
        }
        text=endings[game.scenario] if won else failures.get(getattr(game,'victory_reason',None),'Цель задания не выполнена.')
        self.label(win,text,11,TEXT).config(wraplength=530)

        def resume(aid=None):
            next_game=game.advance_campaign(aid) if won else game.retry_campaign()
            win.destroy()
            self.game=next_game
            self.start_game()
            self.team_board()

        if won and not last:
            next_title=CAMPAIGN_MISSIONS[CAMPAIGN_ORDER[chapter+1]][0]
            self.label(win,'Следующее задание · '+next_title,10,BLUE,True)
            if chapter==len(CAMPAIGN_ORDER)-2:
                self.button(win,'Караван · 45 золота каждому',lambda:resume('supplies'),True)
                self.button(win,'Подкрепление · лучник каждому',lambda:resume('archers'))
            else:
                self.button(win,'К следующему заданию',resume,True)
        elif not won:
            self.button(win,'Повторить задание',resume,True)

        def menu():
            win.destroy()
            self.to_menu()
        self.button(win,'В главное меню',menu)

    def pass_setup(self,scenario='pass'):
        assault=scenario=='capital'
        win=self.dialog('Освободить столицу' if assault else 'Удержать перевал',570,430)
        if not win:
            return
        description=(f'Захватите Столицу Рубежа и удержите её три полных раунда. '
                     f'На всё даётся {CAPITAL_ROUNDS} раунда. Противник получает подкрепления в раундах 5, 10 и 15.'
                     if assault else f'Защищайте Северную и Южную крепости до конца {PASS_ROUNDS}-го раунда. Если падёт хотя бы одна, победят боты.')
        brief=self.label(win,description,12,TEXT)
        brief.config(wraplength=460)
        self.label(win,'Сложность командиров',11,GOLD,True)
        levels=[tk.StringVar(value=DIFFICULTIES[level]) for level in (1,2)]
        for index,value in enumerate(levels):
            row=tk.Frame(win,bg=CARD)
            row.pack(fill='x',padx=18,pady=4)
            tk.Label(row,text=(('Восточный гарнизон','Южный гарнизон') if assault else ('Северный лагерь','Южный лагерь'))[index],bg=CARD,fg=TEXT,font=(self.font,10)).pack(side='left',padx=12)
            menu=tk.OptionMenu(row,value,*DIFFICULTIES)
            menu.config(bg=INK,fg=TEXT,activebackground=CARD,activeforeground=TEXT,relief='flat',width=13)
            menu.pack(side='right',padx=6,pady=4)
        def start():
            win.destroy()
            self.game=Game(scenario=scenario,bot_levels=[DIFFICULTIES.index(value.get()) for value in levels])
            self.start_game()
        self.button(win,'Начать штурм' if assault else 'Начать оборону',start,True)

    def new(self):
        bots=self.bots.get()
        self.game=Game(self.mode.get(),size=MAP_SIZES[self.map_size.get()],bots=bots,max_turns=self.limit.get(),
                       timer=self.seconds.get(),bot_levels=[DIFFICULTIES.index(level.get()) for level in self.levels[:bots]],
                       bot_allies=self.bot_team.get())
        self.start_game()

    def start_game(self):
        self.selected=None; self.announced=False; self.shell(); self.draw(); self.autosave()

    def shell(self):
        self.wipe()
        self.placement=None
        self.view_player=0
        self.terrain_key=None
        self.hover_key=None
        self.minimap_key=None
        self.initial_focus=True
        self.radius=24
        self.pan=[24,28]
        top=tk.Frame(self.content,bg=PANEL); top.pack(fill='x')
        self.toplabel=tk.Label(top,font=(self.font,11),bg=PANEL,fg=TEXT); self.toplabel.pack(side='left',padx=12,pady=3)
        tk.Button(top,text='База знаний · F1',command=self.help,bg=PANEL,fg=MUTED,relief='flat',font=(self.font,10)).pack(side='right',padx=10)
        tk.Button(top,text='Сохранения · F9',command=self.saves,bg=PANEL,fg=MUTED,relief='flat',font=(self.font,10)).pack(side='right',padx=10)
        tk.Button(top,text='Меню',command=self.to_menu,bg=PANEL,fg=MUTED,relief='flat',font=(self.font,10)).pack(side='right',padx=10)
        bottom=tk.Frame(self.content,bg=BG); bottom.pack(side='bottom',fill='x')
        self.save_notice=tk.Label(bottom,text="",bg=BG,fg=MUTED,font=(self.font,10,"bold"),anchor="e")
        self.save_notice.pack(side="right",padx=14)
        self.status=tk.Label(bottom,text='ЛКМ — выбор  ·  ПКМ — действие  ·  Колесо — масштаб  ·  Tab — отряды',font=(self.font,10),bg=BG,fg=MUTED,anchor='w'); self.status.pack(side='left',fill='x',expand=True,padx=15,pady=7)
        body=tk.Frame(self.content,bg=BG); body.pack(fill='both',expand=True)
        rail=tk.Frame(body,bg=PANEL,width=148); rail.pack(side='left',fill='y'); rail.pack_propagate(False)
        tk.Label(rail,text='ИМПЕРИЯ',bg=PANEL,fg=MUTED,font=(self.font,9,'bold'),anchor='w').pack(fill='x',padx=12,pady=(15,8))
        self.resources={}
        for name,color in (('Ход',TEXT),('Золото',GOLD),('Еда',GREEN),('Производство','#f3bb9f'),('Наука',BLUE)):
            card=tk.Frame(rail,bg=CARD)
            card.pack(fill='x',padx=10,pady=3)
            tk.Frame(card,bg=color,width=3).pack(side='left',fill='y')
            glyph={'Ход':'◷','Золото':'●','Еда':'❧','Производство':'⚒','Наука':'✧'}[name]
            tk.Label(card,text=glyph+'  '+name,bg=CARD,fg=color,font=(self.font,9),anchor='w').pack(fill='x',padx=9,pady=(5,0))
            value=tk.Label(card,bg=CARD,fg=color,font=(self.font,18 if name=='Ход' else 13,'bold'),anchor='w')
            value.pack(fill='x',padx=9,pady=(0,5)); self.resources[name]=value
            if name=='Еда':
                self.food_note=tk.Label(card,bg=CARD,fg=MUTED,font=(self.font,8),anchor='w')
                self.food_note.pack(fill='x',padx=9,pady=(0,4))
        self.clock=tk.Label(rail,bg=PANEL,fg=BLUE,font=(self.font,11,'bold'))
        if self.game.timer:
            self.clock.config(text=f'{getattr(self.game,"seconds_left",self.game.timer)} с')
            self.clock.pack()
        self.button(rail,'Экономика · F4',self.economy)
        size=f'{self.game.width} × {self.game.height}'
        tk.Label(rail,text=f'Карта · {size}',bg=PANEL,fg=MUTED,font=(self.font,9,'bold'),
                 anchor='w').pack(fill='x',padx=12,pady=(15,4))
        self.minimap=tk.Canvas(rail,width=124,height=88,bg='#1a2c35',highlightthickness=0,cursor='hand2')
        self.minimap.pack(padx=10)
        self.minimap.bind('<Button-1>',self.jump_map)
        self.button(rail,'К столице · Home',self.focus_capital)
        controls=tk.Frame(rail,bg=PANEL)
        controls.pack(fill='x',padx=10,pady=(1,6))
        for glyph,direction in (('−',-1),('+',1)):
            tk.Button(controls,text=glyph,command=lambda step=direction:self.zoom_center(step),
                      bg=CARD,fg=TEXT,activebackground='#24535a',activeforeground=TEXT,
                      font=(self.font,12,'bold'),relief='flat',takefocus=False
                      ).pack(side='left',fill='x',expand=True,padx=2)
        right=tk.Frame(body,bg=PANEL,width=282); right.pack(side='right',fill='y'); right.pack_propagate(False)
        actions=tk.Frame(right,bg=PANEL); actions.pack(side='bottom',fill='x',pady=(0,8))
        self.journal_button=self.button(actions,'События · F3',self.journal)
        self.units_button=self.button(actions,'Отряды с ходом · Tab',self.next_unit)
        self.research_button=self.button(actions,'Исследования',self.research)
        research_track=tk.Frame(actions,bg=INK,height=4)
        research_track.pack(fill='x',padx=16,pady=(0,4))
        self.research_fill=tk.Frame(research_track,bg=BLUE)
        self.review_button=self.button(actions,'Сводка хода · F6',self.turn_review)
        if self.game.humans==2 or self.game.scenario:
            title='Цели задания · F7' if self.game.scenario else 'Карта команды · F7'
            self.team_button=self.button(actions,title,self.team_board)
        self.end_button=self.button(actions,'Завершить ход · Пробел',self.end,True)
        stage=tk.Frame(body,bg=BG)
        stage.pack(side='left',fill='both',expand=True)
        if self.game.scenario:
            bar=tk.Frame(stage,bg=INK)
            bar.pack(fill='x',padx=(3,3),pady=(3,0))
            if self.game.campaign:
                self.badge(bar,f"I · {self.game.campaign['chapter']+1}/{len(CAMPAIGN_ORDER)}",BLUE)
            self.objective_buttons=[]
            for city in self.game.objective_cities():
                button=tk.Button(bar,command=lambda city=city:self.focus_tile(city['pos']),
                                 bg=CARD,fg=GOLD,activebackground='#24535a',activeforeground=TEXT,
                                 font=(self.font,9,'bold'),relief='flat',padx=6,pady=4,cursor='hand2')
                button.pack(side='left',padx=3,pady=3)
                self.objective_buttons.append((city,button))
            self.point_buttons=[]
            for point in self.game.mission_points:
                button=self.button(bar,'',lambda point=point:self.focus_tile(point['pos']))
                button.pack_configure(side='left',fill='none',padx=3,pady=1)
                self.point_buttons.append((point,button))
            self.wave_badge=self.badge(bar,'',RED) if self.game.scenario=='capital' else None
        self.canvas=tk.Canvas(stage,bg='#152831',highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        self.sidebar=self.scroll_area(right)
        self.sidebar_canvas=self.sidebar.master
        self.canvas.bind('<Button-1>',self.select); self.canvas.bind('<Button-3>',self.action); self.canvas.bind('<Motion>',self.hover)
        self.canvas.bind('<Shift-Button-3>',self.order_route)
        self.canvas.bind('<Control-Button-1>',self.marker_menu)
        self.canvas.bind('<MouseWheel>',self.zoom); self.canvas.bind('<ButtonPress-2>',self.pan_start); self.canvas.bind('<B2-Motion>',self.pan_move)
        self.canvas.bind('<Button-4>',lambda e:self.zoom(e,1)); self.canvas.bind('<Button-5>',lambda e:self.zoom(e,-1))
        self.canvas.bind('<Configure>',self.resize_map)
        self.canvas.bind('<Leave>',lambda event:self.clear_preview())

    def center(self,pos):
        x,y=pos; r=self.radius
        return self.pan[0]+r*HEX_WIDTH*(x+.5*(y%2)),self.pan[1]+r*1.5*y

    def polygon(self,pos,inset=0):
        x,y=self.center(pos); r=self.radius-inset
        return [v for dx,dy in HEX_POINTS for v in (x+r*dx,y+r*dy)]

    def tile(self,event):
        best=None; d=self.radius**2
        row=round((event.y-self.pan[1])/(1.5*self.radius))
        for y in range(max(0,row-1),min(self.game.height,row+2)):
            col=round((event.x-self.pan[0])/(HEX_WIDTH*self.radius)-.5*(y%2))
            for x in range(max(0,col-1),min(self.game.width,col+2)):
                if (x,y) not in self.game.tiles:
                    continue
                cx,cy=self.center((x,y))
                dx,dy=abs(event.x-cx),abs(event.y-cy)
                if dx>HEX_WIDTH*self.radius/2 or dy+dx/HEX_WIDTH>self.radius:
                    continue
                n=dx*dx+dy*dy
                if n<=d:
                    d=n
                    best=(x,y)
        return best

    def object(self):
        if not self.selected: return None
        kind,uid=self.selected
        return next((o for o in (self.game.units if kind=='unit' else self.game.cities) if o['id']==uid),None)

    def draw(self):
        if not self.game or not hasattr(self,'canvas') or not self.canvas.winfo_exists(): return
        g=self.game; p=g.active; player=g.players[p]
        display_p=self.map_player()
        self.toplabel.config(text=NATIONS[p][0],fg=NATIONS[p][1])
        forecast=g.economy_forecast(display_p)
        production=sum(row[3] for row in forecast['cities'])
        science=sum(row[5] for row in forecast['cities'])
        gold_change=forecast['balance']-forecast['treasury']
        food_plans=forecast['food_by_city'].values()
        stock=sum(plan['stock'] for plan in food_plans)
        after=sum(plan['after'] for plan in food_plans)
        grows=sum(plan['grows'] for plan in food_plans)
        deficits=sum(plan['balance']<0 for plan in food_plans)
        values=(f'{g.turn} / {g.max_turns}',f"{forecast['treasury']}  ({gold_change:+d})",
                f'{stock} → {after}',f'+{production} / ход',f'+{science} / ход')
        for label,value in zip(self.resources.values(),values): label.config(text=value)
        self.resources['Золото'].config(fg=RED if forecast['shortfall'] else GOLD)
        notes=[]
        if grows:
            notes.append(f'+{grows} жителей')
        if deficits:
            notes.append(f'Дефицит: {deficits} гор.')
        self.food_note.config(text='\n'.join(notes) or 'Запас → прогноз',fg=RED if deficits else MUTED)
        player=g.players[display_p]
        k=player['research']
        caption=f"Исследования\n{TECHS[k][0]} · {player['science']}/{TECHS[k][1]}" if k else 'Все технологии изучены'
        if k:
            eta=g.research_schedule(display_p,science)[0][2]
            if eta is not None:
                caption+=f' · {eta} ход.'
        self.research_button.config(text=caption,state='disabled' if self.busy or g.winner is not None else 'normal')
        self.research_fill.place(relheight=1,relwidth=min(1,player['science']/TECHS[k][1]) if k else 0)
        self.refresh_journal_button()
        remaining=len(self.ready_units())
        self.units_button.config(text=f'Отряды с ходом: {remaining} · Tab' if remaining else 'Нет отрядов с ходом',
                                 state='normal' if remaining and not self.busy and g.winner is None else 'disabled')
        self.end_button.config(text='Противники ходят…' if self.busy else 'Завершить ход · Пробел',state='disabled' if self.busy or g.winner is not None else 'normal')
        if g.campaign and g.winner is not None:
            self.end_button.config(text='Итог задания',state='normal',command=lambda:self.campaign_result(g))
        issues=sum(1 for _ in g.turn_review(display_p,forecast)) + len(self.stopped_routes(display_p))
        self.review_button.config(text=f'Сводка хода ({issues}) · F6' if issues else 'Сводка хода · F6',
                                  fg=GOLD if issues else TEXT,state='disabled' if self.busy else 'normal')
        if g.humans==2 or g.scenario:
            self.team_button.config(state='disabled' if self.busy else 'normal')
        if g.scenario:
            self.refresh_objectives()
        self.draw_map(); self.panel()
        if g.winner is not None and not self.announced:
            self.announced=True
            if g.campaign:
                self.root.after(50,lambda:self.campaign_result(g))
                return
            won=g.winner<g.humans
            reason='Подсчитаны очки после последнего хода.' if getattr(g,'victory_reason',None)=='score' else 'Партия завершена.'
            scores=g.scores()
            standings='\n'.join(f'{NATIONS[i][0]} — {score}' for i,score in sorted(enumerate(scores),key=lambda row:-row[1])
                                if (i!=1 or g.humans!=2) and (not g.bot_allies or i<=g.humans))
            if g.humans==2:
                standings=standings.replace(NATIONS[0][0]+' —','Союз игроков —')
            if g.bot_allies:
                standings=standings.replace(NATIONS[g.humans][0]+' —','Союз ботов —')
            message=f"{'Победа' if won else 'Поражение'} · {NATIONS[g.winner][0]}\n{reason}\n\n{standings}"
            if g.scenario=='pass':
                reason='Обе крепости удержаны.' if won else 'Одна из крепостей пала.'
                if won and getattr(g,'victory_reason',None)!='pass_held':
                    reason='Обе крепости в безопасности. Вражеская команда разгромлена.'
                message=f"{'Победа' if won else 'Поражение'} · Удержать перевал\\n{reason}"
            if g.scenario=='capital':
                reason='Столица удержана три полных раунда.' if won else (
                    'Время истекло.' if getattr(g,'victory_reason',None)=='capital_timeout' else 'Оба союзника потеряли все города.')
                message=f"{'Победа' if won else 'Поражение'} · Освободить столицу\n{reason}"
            self.root.after(50,lambda:messagebox.showinfo('Итоги партии',message,parent=self.root))

    def refresh_objectives(self):
        game=self.game
        for city,button in self.objective_buttons:
            friendly=0<=city['p']<game.humans
            if game.scenario=='depot':
                name=city['name']
                value='взят' if friendly else 'захватить'
            elif game.scenario=='pass':
                name=city['name'].split()[0]
                value=f"{city['hp']} ОЗ" if friendly else 'пала'
            else:
                name='Столица'
                left=game.remaining_capital_hold()
                value=f'Удержание {3-left}/3' if friendly else 'Захватить'
            button.config(text=f'★ {name} · {value}',fg=GOLD if friendly else RED)
        for point,button in self.point_buttons:
            button.config(text=f"{'✓' if point['done'] else '★'} {point['name']}",
                          fg=GREEN if point['done'] else GOLD)
        if self.wave_badge is not None:
            wave=next((turn for turn in CAPITAL_WAVES if turn>game.turn),None)
            show=wave is not None and game.winner is None and bool(game.capital_reinforcements())
            self.wave_badge.config(text=f'↗ Волна {wave}' if show else 'Волн нет')

    def map_player(self):
        if not self.busy and self.game.active < self.game.humans:
            self.view_player = self.game.active
        return self.view_player

    def draw_map(self):
        if not self.game or not hasattr(self,'canvas') or not self.canvas.winfo_exists(): return
        canvas = self.canvas
        game = self.game
        player = self.map_player()
        self.hover_key = None
        self.seen = frozenset(map(tuple, game.players[player]['seen']))
        self.visible = frozenset(game.visible(player))
        key = (game, self.seen, self.visible, self.radius)
        if key != self.terrain_key:
            old=self.terrain_key
            if old and old[0] is game and old[3]==self.radius:
                changed=(self.seen ^ old[1]) | (self.visible ^ old[2])
                for x,y in changed:
                    canvas.delete(f'tile_{x}_{y}')
            else:
                canvas.delete('terrain')
                changed=game.tiles
            for pos in changed:
                self.draw_terrain(pos,game.tiles[pos])
            canvas.tag_lower('terrain')
            self.terrain_key = key
        canvas.delete('objects')
        canvas.delete('points')
        canvas.delete('route')
        self.move_costs,self.route_parents={},{}
        selected = self.object()
        self.map_units = {tuple(u['pos']): u for u in game.units if tuple(u['pos']) in self.visible}
        self.map_cities = {tuple(c['pos']): c for c in game.cities if tuple(c['pos']) in self.seen}
        for pos, city in self.map_cities.items():
            color = self.city_color(city)
            for loc in game.neighbors(pos):
                if loc in self.seen and game.tiles[loc] not in ('water', 'mountain'):
                    canvas.create_polygon(self.polygon(loc, 2), fill='', outline=color, width=1, tags='objects')
        if selected and 'kind' in selected and selected['p']==game.active and not self.busy:
            pos = tuple(selected['pos'])
            self.move_costs,self.route_parents=game.movement_options(selected)
            for loc in self.move_costs:
                if loc != pos and loc in self.visible:
                    canvas.create_polygon(self.polygon(loc,3),fill='',outline='#a6e5e8',width=2,tags='objects')
            for loc in vision_area(*pos,TROOPS[selected['kind']][4],game.width,game.height):
                if loc in self.visible and (loc in self.map_units or loc in self.map_cities) and game.preview(selected,loc):
                    canvas.create_polygon(self.polygon(loc,3),fill='',outline='#ff9e84',width=2,tags='objects')
        for site in game.sites:
            pos=tuple(site)
            if pos in self.seen:
                x,y=self.center(pos)
                canvas.create_text(x,y,text='◇',fill=GOLD,font=(self.font,int(self.radius*.8),'bold'),tags='objects')
        for point in game.control_points:
            pos=tuple(point['pos'])
            if pos not in self.seen:
                continue
            _,glyph,color,_=CONTROL_POINTS[point['kind']]
            holder=self.map_units.get(pos)
            x,y=self.center(pos)
            if holder:
                x+=self.radius*.58
                y-=self.radius*.46
            r=max(5,self.radius*.30)
            rim=NATIONS[holder['p']][1] if holder and holder['kind']!='settler' else color
            canvas.create_oval(x-r,y-r,x+r,y+r,fill=INK,outline=rim,width=1,tags='points')
            canvas.create_text(x,y,text=glyph,fill=color,font=(self.font,max(6,int(r)),'bold'),tags='points')
        if self.placement:
            for pos in game.deployment_options(self.placement[0]):
                canvas.create_polygon(self.polygon(pos,3),outline=GOLD,fill='',width=3,tags='objects')
        if selected:
            canvas.create_polygon(self.polygon(selected['pos'],1),fill='',outline='#fff0be',width=3,tags='objects')
        for pos, city in self.map_cities.items():
            self.draw_city(pos, city)
        for pos, unit in self.map_units.items():
            self.draw_unit(pos, unit)
        if selected and selected.get('destination') and selected['p']==player and not self.busy:
            self.paint_route(selected,game.travel_plan(selected,selected['destination']),'objects')
        canvas.tag_raise('points')
        self.draw_team_markers(player)
        self.draw_minimap()

    def draw_team_markers(self,player):
        goal_positions=[tuple(city['pos']) for city in self.game.objective_cities()]
        goal_positions.extend(tuple(point['pos']) for point in self.game.mission_points)
        for pos in goal_positions:
            if pos in self.seen:
                self.canvas.create_polygon(self.polygon(pos,2),fill='',outline=GOLD,dash=(4,2),
                                           width=2,tags='objects')
        for marker in self.game.team_markers(player):
            _,glyph,color=TACTICAL_MARKERS[marker['kind']]
            x,y=self.center(marker['pos'])
            x+=self.radius*.46
            y-=self.radius*.50
            r=max(8,self.radius*.37)
            self.canvas.create_oval(x-r,y-r,x+r,y+r,fill=INK,outline=color,width=2,tags='objects')
            self.canvas.create_text(x,y,text=glyph,fill=color,font=(self.font,max(8,int(r)),'bold'),tags='objects')

    def draw_minimap(self):
        game=self.game
        canvas=self.minimap
        cell_w=124/game.width
        cell_h=88/game.height
        key=(self.seen,self.visible,tuple((pos,city['p']) for pos,city in self.map_cities.items()))
        if key!=self.minimap_key:
            canvas.delete('all')
            for x,y in self.seen:
                fill=PALETTE[game.tiles[x,y]][0 if (x,y) in self.visible else 1]
                canvas.create_rectangle(x*cell_w,y*cell_h,(x+1)*cell_w,(y+1)*cell_h,fill=fill,outline='')
            for (x,y),city in self.map_cities.items():
                mid_x=(x+.5)*cell_w
                mid_y=(y+.5)*cell_h
                canvas.create_rectangle(mid_x-2,mid_y-2,mid_x+2,mid_y+2,fill=self.city_color(city),outline='')
            for point in game.control_points:
                x,y=point['pos']
                if (x,y) in self.seen:
                    mid_x=(x+.5)*cell_w
                    mid_y=(y+.5)*cell_h
                    color=CONTROL_POINTS[point['kind']][2]
                    canvas.create_oval(mid_x-1.5,mid_y-1.5,mid_x+1.5,mid_y+1.5,fill=color,outline='')
            self.minimap_key=key
            self.map_frame=canvas.create_rectangle(0,0,0,0,outline=TEXT,width=1)
        self.draw_minimap_view()

    def draw_minimap_view(self):
        if self.minimap_key is None: return
        scale_x=124/(self.game.width*HEX_WIDTH*self.radius)
        scale_y=88/(self.game.height*1.5*self.radius)
        start_x=.5*HEX_WIDTH*self.radius-self.pan[0]
        start_y=.5*1.5*self.radius-self.pan[1]
        self.minimap.coords(self.map_frame,start_x*scale_x,start_y*scale_y,
                            (start_x+self.canvas.winfo_width())*scale_x,
                            (start_y+self.canvas.winfo_height())*scale_y)

    def jump_map(self,event):
        x=min(self.game.width-1,max(0,int(event.x*self.game.width/124)))
        y=min(self.game.height-1,max(0,int(event.y*self.game.height/88)))
        self.focus_tile((x,y))

    def focus_tile(self,pos):
        x,y=self.center(pos)
        self.move_map(self.canvas.winfo_width()/2-x,self.canvas.winfo_height()/2-y)

    def focus_capital(self):
        if not self.game or not self.canvas.winfo_exists(): return
        p=self.map_player()
        cities=self.game.owned(p)
        city=next((city for city in cities if city.get('capital')),cities[0] if cities else None)
        if city:
            self.focus_tile(city['pos'])

    def resize_map(self,event):
        if self.initial_focus and event.width>1 and event.height>1:
            self.initial_focus=False
            self.focus_capital()
        else:
            self.draw_minimap_view()

    def draw_terrain(self, pos, terrain):
        c = self.canvas
        x,y = self.center(pos)
        r = self.radius
        if pos not in self.seen:
            c.create_polygon(self.polygon(pos),fill='#1a2c35',outline='#243a43',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
            return
        lit = pos in self.visible
        c.create_polygon(self.polygon(pos),fill=PALETTE[terrain][0 if lit else 1],outline='#2b4147',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
        if terrain == 'forest':
            for dx,dy in ((-.31,.19),(.20,.02),(.04,.32)):
                tx,ty = x+dx*r,y+dy*r
                c.create_polygon(tx,ty-.61*r,tx-.25*r,ty+.17*r,tx+.25*r,ty+.17*r,fill='#224335' if lit else '#25352f',outline='',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
        elif terrain == 'mountain':
            c.create_polygon(x-r*.65,y+r*.4,x-r*.05,y-r*.65,x+r*.65,y+r*.4,fill='#455661' if lit else '#34414c',outline='',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
            c.create_polygon(x-r*.25,y-r*.25,x-r*.05,y-r*.65,x+r*.2,y-r*.25,fill='#c4cbc3' if lit else '#748086',outline='',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
        elif terrain == 'hill':
            c.create_arc(x-r*.6,y-r*.34,x+r*.6,y+r*.61,start=0,extent=180,fill='#b29c6f' if lit else '#66583e',outline='',tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))
        elif terrain == 'water' and (pos[0]+pos[1])%2==0:
            for dy in (-.11,.13):
                c.create_line(x-r*.42,y+r*dy,x,y+r*(dy-.08),x+r*.42,y+r*dy,fill='#4b8192' if lit else '#38586a',smooth=True,tags=('terrain',f'tile_{pos[0]}_{pos[1]}'))

    def city_color(self, city):
        return NATIONS[city['p']][1] if city['p']>=0 else '#ded0b6'

    def health_bar(self, x, y, width, fraction):
        c = self.canvas
        fraction = min(1, max(0, fraction))
        height = 2 if self.radius<18 else 3
        c.create_rectangle(x,y,x+width,y+height,fill=INK,outline='',tags='objects')
        if fraction:
            color = '#bde489' if fraction>.55 else '#ffd078' if fraction>.27 else '#ff8b82'
            c.create_rectangle(x,y,x+width*fraction,y+height,fill=color,outline='',tags='objects')

    def draw_city(self, pos, city):
        c = self.canvas
        x,y = self.center(pos)
        r = self.radius
        col = self.city_color(city)
        cx = x-.25*r if pos in self.map_units else x
        w = .37*r
        c.create_polygon(cx-w,y-.51*r,cx+w,y-.51*r,cx+w,y+.30*r,cx,y+.49*r,cx-w,y+.30*r,
                         fill=INK,outline=col,width=2,tags='objects')
        c.create_polygon(cx-w*.64,y-.27*r,cx-w*.64,y-.41*r,cx-w*.28,y-.41*r,cx-w*.28,y-.23*r,
                         cx+w*.28,y-.23*r,cx+w*.28,y-.41*r,cx+w*.64,y-.41*r,cx+w*.64,y+.07*r,cx-w*.64,y+.07*r,
                         fill=col,outline='',tags='objects')
        if city.get('capital'):
            c.create_text(cx,y-.65*r,text='★',fill=GOLD,font=(self.font,max(7,int(r*.43)),'bold'),tags='objects')
        if pos in self.visible:
            self.health_bar(cx-.70*w,y+.15*r,1.4*w,city['hp']/self.game.max_hp(city))

    def draw_unit(self, pos, unit):
        c = self.canvas
        x,y = self.center(pos)
        r = self.radius
        in_city = pos in self.map_cities
        if in_city:
            x+=.46*r
        w = r*(.22 if in_city else .37)
        col = NATIONS[unit['p']][1]
        c.create_oval(x-w,y-w,x+w,y+w,fill=INK,outline=col,width=2,tags='objects')
        glyph={'warrior':'В','scout':'Р','archer':'Л','rider':'К','catapult':'Т','guard':'Г','settler':'П'}[unit['kind']]
        c.create_text(x,y,text=glyph,fill=TEXT,font=(self.font,max(6,int(w*(.88 if in_city else 1.05))),'bold'),tags='objects')
        if not in_city:
            self.health_bar(x-.28*r,y+.46*r,.56*r,unit['hp']/TROOPS[unit['kind']][1])
        if unit['mp']==0:
            c.create_oval(x-w*.25,y-w-3,x+w*.25,y-w+1,fill='#f4eddf',outline=INK,tags='objects')

    def scroll_sidebar(self,event):
        widget=event.widget
        while widget is not None:
            if getattr(widget,'scroll_surface',False):
                direction=-1 if event.num==4 or getattr(event,'delta',0)>0 else 1
                widget.yview_scroll(direction,'units')
                return 'break'
            widget=getattr(widget,'master',None)

    def scroll_page(self,event,direction):
        if isinstance(event.widget,(tk.Text,tk.Listbox)):
            return
        if self.active_dialog():
            target=getattr(self.modal,'page_surface',None)
        elif not self.game and hasattr(self,'menu_tab') and self.menu_tab.get()=='history':
            target=self.history_canvas
        else:
            target=getattr(self,'sidebar_canvas',None)
        if target is not None and target.winfo_exists():
            target.yview_scroll(direction,'pages')
            return 'break'

    def reveal_focused_control(self,event):
        item=event.widget
        widget=item
        while widget is not None:
            if getattr(widget,'scroll_surface',False):
                region=widget.bbox('all')
                if region is None or region[3]<=widget.winfo_height():
                    return
                top=widget.canvasy(0)
                item_top=top+item.winfo_rooty()-widget.winfo_rooty()
                item_bottom=item_top+item.winfo_height()
                if item_top<top:
                    widget.yview_moveto(item_top/region[3])
                elif item_bottom>top+widget.winfo_height():
                    widget.yview_moveto((item_bottom-widget.winfo_height())/region[3])
                return
            widget=getattr(widget,'master',None)

    def badge(self,parent,text,color=GOLD):
        chip=tk.Label(parent,text=text,bg=INK,fg=color,font=(self.font,9,'bold'),padx=8,pady=4)
        chip.pack(side='left',padx=(0,5),pady=2)
        return chip

    def summary_card(self,parent,symbol,title,tags,command,action='На карте ›'):
        card=tk.Frame(parent,bg=CARD)
        card.pack(fill='x',pady=3)
        icon=tk.Label(card,text=symbol,bg=INK,fg=GOLD,font=(self.font,14,'bold'),width=3,pady=4)
        icon.pack(side='left',padx=8,pady=6)
        jump=tk.Button(card,text=action,command=command,bg=INK,fg=BLUE,activebackground=CARD,
                       activeforeground=TEXT,relief='flat',cursor='hand2',padx=8,pady=5)
        jump.pack(side='right',padx=8)
        content=tk.Frame(card,bg=CARD)
        content.pack(side='left',fill='both',expand=True,pady=4)
        tk.Label(content,text=title,bg=CARD,fg=TEXT,font=(self.font,11,'bold'),anchor='w'
                 ).pack(fill='x')
        badges=tk.Frame(content,bg=CARD)
        badges.pack(fill='x')
        for text,color in tags:
            self.badge(badges,text,color)

    def panel(self):
        for child in self.sidebar.winfo_children():
            child.destroy()
        self.preview_label=None
        game=self.game
        player=self.map_player()
        obj=self.object()
        if self.busy:
            self.label(self.sidebar,'Ход противников',18,BLUE,True)
        elif obj and obj['p']==player:
            if 'kind' in obj:
                self.unit_panel(obj,player)
            else:
                self.city_panel(obj,player)
        else:
            self.label(self.sidebar,'Ваша держава',18,NATIONS[player][1],True)
            self.metrics(self.sidebar,(
                ('Города',len(game.owned(player))),
                ('Армия',sum(unit['p']==player for unit in game.units)),
                ('Наука',f"{len(game.players[player]['tech'])}/{len(TECHS)-1}"),
            ))
            self.button(self.sidebar,'Города и отряды · F2',self.empire)
            events=game.events_for(player)
            if events:
                self.label(self.sidebar,events[0]['text'],9,MUTED)

    def metrics(self,parent,values):
        row=tk.Frame(parent,bg=PANEL)
        row.pack(fill='x',padx=12,pady=(4,7))
        for i,(caption,value) in enumerate(values):
            columns=2 if len(values)==4 else len(values)
            row.columnconfigure(i%columns,weight=1,uniform='metrics')
            card=tk.Frame(row,bg=CARD)
            card.grid(row=i//columns,column=i%columns,sticky='nsew',padx=2)
            tk.Label(card,text=value,bg=CARD,fg=TEXT,font=(self.font,12,'bold')).pack(pady=(5,0))
            tk.Label(card,text=caption,bg=CARD,fg=MUTED,font=(self.font,8)).pack(pady=(1,5))

    def meter(self,parent,title,value,total,color):
        box=tk.Frame(parent,bg=CARD)
        box.pack(fill='x',padx=14,pady=(4,6))
        line=tk.Frame(box,bg=CARD)
        line.pack(fill='x',padx=9,pady=(5,1))
        tk.Label(line,text=title,bg=CARD,fg=MUTED,font=(self.font,9)).pack(side='left')
        tk.Label(line,text=f'{value} / {total}',bg=CARD,fg=TEXT,font=(self.font,9,'bold')).pack(side='right')
        track=tk.Frame(box,bg=INK,height=4)
        track.pack(fill='x',padx=9,pady=(3,8))
        fraction=min(1,max(0,value/total))
        if fraction:
            tk.Frame(track,bg=color).place(relwidth=fraction,relheight=1)

    def unit_panel(self,unit,player):
        game=self.game
        kind=unit['kind']
        name,max_hp,_,max_move,reach,*_=TROOPS[kind]
        convoy=unit['id'] in game.mission_units
        self.label(self.sidebar,'Обоз' if convoy else name,18,NATIONS[player][1],True)
        self.meter(self.sidebar,'Здоровье',unit['hp'],max_hp,GREEN)
        self.metrics(self.sidebar,(('Сила',game.strength(unit)),('Дальность',reach),('Движение',f"{unit['mp']}/{max_move}")))
        if unit['hp']<max_hp:
            sources=game.healing_sources(unit,include_next_research=True)
            recovered=min(max_hp-unit['hp'],sum(amount for _,amount in sources))
            self.badge(self.sidebar,f'Лечение в конце хода  +{recovered} ОЗ',GREEN if recovered else MUTED
                       ).pack_configure(side='top',anchor='w',padx=10)
            text='Отряд уже атаковал' if unit['acted'] else ' · '.join(f'{label} +{amount}' for label,amount in sources)
            self.label(self.sidebar,text,9,MUTED)
        if self.game.winner is None and convoy:
            self.label(self.sidebar,'Доведите обоз до склада союзников.',10,GOLD)
        elif self.game.winner is None and kind=='settler':
            problem=game.settlement_problem(unit['pos'])
            self.button(self.sidebar,'Основать город',lambda:self.found(unit['id']),True).config(
                state='disabled' if problem else 'normal')
            self.label(self.sidebar,problem or 'Наведите на клетку, чтобы оценить место для города.',9,MUTED)
        city=game.city_at(unit['pos'])
        if city and city['p']==player:
            self.button(self.sidebar,'Управлять городом',lambda:self.choose_city(city['id']))
        if unit['mp'] and game.winner is None:
            waiting=unit.get('waiting',False)
            label='Вернуть в очередь отрядов' if waiting else 'Ждать до следующего хода'
            self.button(self.sidebar,label,lambda:self.wait_order(unit['id'],not waiting))
        if unit.get('destination') or unit.get('route_notice'):
            self.label(self.sidebar,unit.get('route_notice') or 'Следует маршруту',9,BLUE)
            self.button(self.sidebar,'Снять приказ',lambda:self.cancel_route(unit))
        self.preview_label=self.label(self.sidebar,'',10,RED,True)
        self.preview_label.config(height=5,anchor='nw')
        self.clear_preview()

    def wait_order(self,uid,waiting):
        if not self.game.set_waiting(uid,waiting):
            return
        self.draw()
        self.status.config(text='Отряд ждёт до следующего хода' if waiting else 'Отряд возвращён в очередь')

    def food_outcome(self,plan):
        if plan['grows']:
            return f"+1 житель · запас {plan['after']}"
        if plan['balance']<0:
            return f"Дефицит {abs(plan['balance'])} · запас {plan['after']}"
        if plan['at_capacity']:
            return f"Предел населения · запас {plan['after']}"
        if plan['turns'] is not None:
            return f"Рост через {plan['turns']} ход. · запас {plan['after']}"
        return f"Рост приостановлен · запас {plan['after']}"

    def city_panel(self,city,player):
        game=self.game
        self.label(self.sidebar,('★ ' if city.get('capital') else '')+city['name'],17,NATIONS[player][1],True)
        self.button(self.sidebar,'Открыть город',lambda:self.city_overview(city),True)
        self.meter(self.sidebar,'Здоровье города',city['hp'],game.max_hp(city),GREEN)
        food,production,gold,science=game.yields(city)
        plan=game.food_forecast(city,food)
        self.metrics(self.sidebar,(('Еда',f"{plan['balance']:+d}"),('Производство',f'+{production}'),
                                   ('Золото',f'+{gold}'),('Наука',f'+{science}')))
        self.label(self.sidebar,f"Население: {city['pop']}",9,MUTED)
        if not plan['at_capacity']:
            self.meter(self.sidebar,'Запас до роста',plan['stock'],plan['threshold'],GREEN)
        self.label(self.sidebar,self.food_outcome(plan),9,MUTED)
        key=city['queue']
        if key:
            name=TROOPS[key][0] if key in TROOPS else BUILDINGS[key][0]
            progress=city['progress']
            cost=game.cost(key)
            self.meter(self.sidebar,name,progress,cost,BLUE)
            if key in TROOPS and progress>=cost and game.deployment_tile(city) is not None:
                self.label(self.sidebar,'Готов к размещению на карте',9,GOLD)
            elif key in TROOPS and progress>=cost and game.deployment_tile(city) is None:
                self.label(self.sidebar,'Готовый отряд ждёт свободную клетку',9,RED)
            else:
                turns=max(0,(cost-progress+production-1)//production)
                if turns:
                    self.label(self.sidebar,f'До завершения: {turns} ход.',9,MUTED)
        else:
            self.label(self.sidebar,'Нет заказа на производство',10,MUTED)
        if game.winner is None:
            self.button(self.sidebar,'Очередь производства',lambda:self.production(city),True)
            if city.get('reserve'):
                self.button(self.sidebar,f"Резерв · {len(city['reserve'])}",lambda:self.reserve(city))
            if key:
                price=game.rush_price(city)
                button=self.button(self.sidebar,f'Завершить за {price} золота',lambda:self.rush(city['id']))
                if price>game.players[player]['gold']:
                    button.config(state='disabled',disabledforeground=MUTED)
        if game.winner is None:
            self.button(self.sidebar,'Управление городом',lambda:self.manage_city(city))
        self.button(self.sidebar,'Из чего складывается доход',lambda:self.economy(city['id']))
        names=', '.join(BUILDINGS[key][0] for key in city['buildings'])
        if names:
            self.label(self.sidebar,'Здания: '+names,9,MUTED)

    def city_overview(self,city):
        win=self.dialog(city['name'],810,535)
        if win is None:
            return
        game=self.game
        food,production,gold,science=game.yields(city)
        plan=game.food_forecast(city,food)
        self.metrics(win,(('Еда за ход',f"{plan['balance']:+d}"),('Производство',f'+{production}'),
                          ('Золото',f'+{gold}'),('Наука',f'+{science}')))
        content=tk.Frame(win,bg=PANEL)
        content.pack(fill='both',expand=True,padx=14,pady=(0,12))
        land=tk.Frame(content,bg=INK)
        land.pack(side='left',fill='both',expand=True,padx=(0,8))
        self.label(land,'Окрестности',13,GOLD,True)
        canvas=tk.Canvas(land,width=278,height=188,bg=INK,highlightthickness=0)
        canvas.pack(padx=6)
        current=tuple(city['pos'])
        source_x=HEX_WIDTH*(current[0]+.5*(current[1]%2))
        for cell in (current,*game.neighbors(current)):
            x=139+31*(HEX_WIDTH*(cell[0]+.5*(cell[1]%2))-source_x)
            y=92+46.5*(cell[1]-current[1])
            terrain=game.tiles[cell]
            points=[coordinate for dx,dy in HEX_POINTS for coordinate in (x+29*dx,y+29*dy)]
            canvas.create_polygon(points,fill=PALETTE[terrain][0],outline=GOLD if cell==current else '#597584')
            text='★' if cell==current else {
                'grass':'+1 еда','forest':'+1 пр-во','hill':'+2 пр-во',
                'water':'Рыба' if 'pier' in city['buildings'] else 'Вода',
                'mountain':'Руда' if 'mine' in city['buildings'] else 'Горы'}[terrain]
            canvas.create_text(x,y,text=text,fill=TEXT,font=(self.font,9,'bold'))
        self.label(land,self.food_outcome(plan),10,MUTED)
        if 'pier' in city['buildings']:
            self.label(land,'Вода даёт до +3 еды с пристани.',9,MUTED)
        details=self.scroll_area(content)
        self.label(details,f"Население {city['pop']}  ·  ОЗ {city['hp']}/{game.max_hp(city)}",11,GOLD,True)
        key=city['queue']
        if key:
            title=TROOPS[key][0] if key in TROOPS else BUILDINGS[key][0]
            self.meter(details,title,city['progress'],game.cost(key),BLUE)
            if city['progress']<game.cost(key):
                remaining=(game.cost(key)-city['progress']+production-1)//production
                self.label(details,f'До готовности {remaining} ход.',10,MUTED)
        else:
            self.label(details,'Город без заказа',10,MUTED)
        names=', '.join(BUILDINGS[k][0] for k in city['buildings'])
        self.label(details,'Постройки',11,GOLD,True)
        self.label(details,names or 'Пока нет построек',10,MUTED)
        def open_panel(callback):
            win.destroy()
            callback()
        if game.winner is None:
            self.button(details,'Очередь производства',lambda:open_panel(lambda:self.production(city)),True)
            if city.get('reserve'):
                self.button(details,f"Резерв · {len(city['reserve'])}",lambda:open_panel(lambda:self.reserve(city)))
            self.button(details,'Управление городом',lambda:open_panel(lambda:self.manage_city(city)))
        self.button(details,'Расчёт дохода',lambda:open_panel(lambda:self.economy(city['id'])))

    def manage_city(self,city):
        win=self.dialog(city['name'],450,340)
        if not win: return
        self.label(win,'★ Столица' if city.get('capital') else 'Город',13,GOLD,True)
        def rename():
            name=simpledialog.askstring('Название','Новое название города',initialvalue=city['name'],parent=self.root)
            if name is None: return
            if not self.game.rename(city,name):
                messagebox.showinfo('Название','Выберите уникальное название длиной от 1 до 32 символов.',parent=self.root)
                return
            win.destroy(); self.draw()
        self.button(win,'Переименовать',rename)
        if not city.get('capital') and city['id'] not in self.game.objectives:
            reward=self.game.raze_reward(city)
            def raze():
                if messagebox.askyesno('Разрушить город',f"Разрушить {city['name']} и получить {reward} золота? Здания и заказ будут потеряны.",parent=self.root):
                    self.game.raze(city); win.destroy()
                    if self.game.campaign and self.game.winner is not None:
                        self.autosave()
                    self.clear()
                    if not self.game.players[self.game.active]['alive'] and self.game.winner is None: self.end()
            self.button(win,f'Разграбить и разрушить · +{reward} золота',raze)
        else:
            protected='Столица' if city.get('capital') else 'Цель задания'
            self.label(win,protected+' защищена от разрушения.',10,MUTED)

    def clear_preview(self):
        label=getattr(self,'preview_label',None)
        if label is not None and label.winfo_exists():
            label.config(text='')
        self.canvas.delete('route')
        self.hover_key=None

    def select(self,e):
        if self.busy: return
        loc=self.tile(e)
        if not loc: return
        g=self.game
        if self.placement:
            city,index=self.placement
            if g.deploy_reserve(city,index,loc):
                self.placement=None; self.draw()
                self.status.config(text='Отряд размещён')
            else: self.status.config(text='Выбери свободную клетку в золотой рамке. Esc — отмена.')
            return
        u=g.unit_at(loc); city=g.city_at(loc)
        if u and u['p']==g.active and self.selected!=('unit',u['id']): self.selected=('unit',u['id'])
        elif city and city['p']==g.active: self.selected=('city',city['id'])
        elif u and u['p']==g.active: self.selected=('unit',u['id'])
        else: self.selected=None
        self.draw()

    def action(self,e):
        if self.busy or self.placement or self.game.winner is not None: return
        obj=self.object(); loc=self.tile(e)
        if obj and 'kind' in obj and loc:
            before=tuple(obj['pos'])
            was_site=list(loc) in self.game.sites
            battle=self.game.preview(obj,loc)
            if not self.game.act(obj['id'],loc):
                self.status.config(text='Действие недоступно. Проверьте подсветку, дальность и очки движения.')
                return
            point=self.game.control_point(loc)
            note=''
            if battle:
                note=next(event['text'] for event in self.game.events_for(self.game.active) if event['kind']=='Бой')
            elif was_site and list(loc) not in self.game.sites:
                note='Руины исследованы · +20 золота в казну'
            elif point and obj['kind']!='settler':
                name,_,_,bonus=CONTROL_POINTS[point['kind']]
                note=f'Точка занята · {name} · {bonus}'
            if self.game.campaign and self.game.winner is not None:
                self.autosave()
            self.draw()
            if note:
                self.status.config(text=note)
            if battle:
                self.map_pulse(loc,RED)
            elif before!=tuple(obj['pos']):
                self.map_pulse(loc,BLUE)

    def map_pulse(self,pos,color):
        canvas=self.canvas
        canvas.delete('impact')
        item=canvas.create_oval(0,0,0,0,outline=color,width=2,tags='impact')

        def animate(frame=0):
            if not canvas.winfo_exists() or item not in canvas.find_withtag('impact'):
                return
            if frame==6:
                canvas.delete(item)
                return
            x,y=self.center(pos)
            radius=self.radius*(.36+.09*frame)
            canvas.coords(item,x-radius,y-radius,x+radius,y+radius)
            canvas.itemconfigure(item,width=max(1,3-frame//2))
            self.root.after(35,animate,frame+1)
        animate()

    def marker_menu(self,event):
        game=self.game
        if self.busy or self.placement or self.active_dialog() or game.humans!=2 or game.winner is not None:
            return 'break'
        pos=self.tile(event)
        if pos not in self.seen:
            return 'break'
        win=self.dialog('Метка команды',415,330)
        if win is None:
            return 'break'
        self.label(win,TERRAIN[game.tiles[pos]][0],11,MUTED)
        def change(kind):
            if game.set_marker(pos,kind):
                win.destroy()
                self.draw()
        for kind,(name,glyph,color) in TACTICAL_MARKERS.items():
            self.button(win,f'{glyph}  {name}',lambda kind=kind:change(kind)).config(fg=color)
        if any(tuple(marker['pos'])==pos for marker in game.markers):
            self.button(win,'Удалить метку',lambda:change(None))
        return 'break'

    def team_board(self):
        if not self.game or self.busy or (self.game.humans!=2 and not self.game.scenario):
            return
        game=self.game
        win=self.dialog('Цели задания' if game.scenario else 'Карта команды',620,530)
        if win is None:
            return
        bar=tk.Frame(win,bg=PANEL)
        bar.pack(fill='x',padx=12,pady=(6,0))
        if game.humans==2:
            self.badge(bar,'⌖  Метка: Ctrl + ЛКМ',BLUE)
        self.badge(bar,f'Раунд {game.turn}/{game.max_turns}')
        if game.ally_gold_forecast(1) is not None:
            self.button(win,'Передать золото союзнику',lambda:self.open_gold_transfer(win),True).pack_configure(side='bottom')
        frame=self.scroll_area(win)
        def jump(pos):
            win.destroy()
            self.focus_tile(pos)
        if game.scenario:
            title,brief,_=CAMPAIGN_MISSIONS[game.scenario]
            self.label(frame,title,14,GOLD,True)
            self.label(frame,brief,11,TEXT).config(wraplength=480)
        for point in game.mission_points:
            self.button(frame,('✓ ' if point['done'] else '★ ')+point['name'],
                        lambda point=point:jump(point['pos']))
        if game.scenario=='convoy':
            for unit in game.units:
                if unit['id'] in game.mission_units:
                    self.button(frame,f"Обоз · {NATIONS[unit['p']][0]} · {unit['hp']} ОЗ",
                                lambda unit=unit:jump(unit['pos']))
        if game.scenario=='depot':
            for city in game.objective_cities():
                held=0<=city['p']<game.humans
                self.button(frame,('✓ ' if held else '★ ')+city['name'],lambda city=city:jump(city['pos']))
        if game.scenario=='pass':
            self.label(frame,'Крепости',11,GOLD,True)
            for city in game.objective_cities():
                held=city['p']<game.humans
                self.button(frame,f"★ {city['name']} · "+('удерживается' if held else 'пала'),
                            lambda city=city:jump(city['pos'])).config(fg=GREEN if held else RED)
        if game.scenario=='capital':
            for city in game.objective_cities():
                held=city['p']<game.humans
                progress=f'Осталось полных раундов: {game.remaining_capital_hold()}' if held else 'Захватите город'
                self.button(frame,f"★ {city['name']} · {progress}",lambda city=city:jump(city['pos'])).config(fg=GOLD)
            upcoming=next((r for r in CAPITAL_WAVES if r>game.turn),None)
            if upcoming and game.capital_reinforcements() and game.winner is None:
                self.label(frame,f'Вражеское подкрепление · раунд {upcoming}',10,RED)
        if game.humans!=2:
            return
        self.label(frame,'Метки',12,TEXT,True)
        if not game.markers:
            self.label(frame,'Нет меток',10,MUTED)
        for marker in game.team_markers(self.map_player()):
            name,glyph,color=TACTICAL_MARKERS[marker['kind']]
            x,y=marker['pos']
            self.button(frame,f'{glyph} {name} · {x+1}, {y+1} · Игрок {marker["player"]+1}',
                        lambda marker=marker:jump(marker['pos'])).config(fg=color)

    def open_gold_transfer(self,board):
        board.destroy()
        game=self.game
        win=self.dialog('Передать золото',460,310)
        if win is None:
            return
        ally=1-game.active
        self.label(win,f'Союзник: {NATIONS[ally][0]}',12,GOLD,True)
        maximum=game.players[game.active]['gold']
        self.label(win,f'Сумма от 1 до {maximum} золота',10,MUTED)
        amount=tk.StringVar(value=str(min(25,maximum)))
        entry=tk.Entry(win,textvariable=amount,bg=INK,fg=TEXT,insertbackground=TEXT,relief='flat',font=(self.font,12))
        entry.pack(fill='x',padx=18,pady=(2,7),ipady=5)
        preview=self.label(win,'',10,MUTED)

        def value():
            try:
                return int(amount.get())
            except ValueError:
                return 0

        def confirm():
            if game.send_ally_gold(value()):
                win.destroy()
                self.draw()
                self.status.config(text='Золото передано союзнику. Запись добавлена в F4 и журнал.')
        submit=self.button(win,'Подтвердить перевод',confirm,True)

        def update(*_):
            forecast=game.ally_gold_forecast(value())
            submit.config(state='normal' if forecast is not None else 'disabled')
            if forecast is None:
                preview.config(text=f'Введите целое число от 1 до {maximum}.',fg=MUTED)
            elif forecast['shortfall']:
                preview.config(text=f"После содержания: 0. Будет распущено отрядов: {forecast['shortfall']}.",fg=RED)
            else:
                preview.config(text=f"После содержания останется {forecast['balance']} золота.",fg=GREEN)

        amount.trace_add('write',update)
        update()
        entry.focus_set()
        entry.select_range(0,'end')

    def order_route(self,event):
        if self.busy or self.placement or self.active_dialog():
            return 'break'
        unit=self.object()
        pos=self.tile(event)
        if unit and 'kind' in unit and pos:
            if self.game.order_travel(unit,pos):
                self.draw()
                self.status.config(text=unit.get('route_notice') or ('Маршрут задан' if unit.get('destination') else 'Отряд прибыл'))
            else:
                self.status.config(text='Нет пути по разведанным проходимым клеткам.')
        return 'break'

    def cancel_route(self,unit):
        self.game.cancel_travel(unit)
        self.draw()

    def paint_route(self,unit,plan,tag):
        if not plan:
            return
        points=[*self.center(unit['pos'])]
        for pos,_ in plan:
            points.extend(self.center(pos))
        self.canvas.create_line(*points,fill=BLUE,width=2,dash=(5,3),arrow='last',tags=tag)
        for index,(pos,turn) in enumerate(plan):
            if index+1<len(plan) and plan[index+1][1]==turn:
                continue
            x,y=self.center(pos)
            self.canvas.create_oval(x-9,y-10,x+9,y+8,fill=INK,outline=BLUE,tags=tag)
            self.canvas.create_text(x,y-1,text=str(turn+1),fill=TEXT,font=(self.font,8,'bold'),tags=tag)

    def hover(self,e):
        if not self.game: return
        loc=self.tile(e)
        planning=bool(getattr(e,'state',0)&1)
        hover=(loc,planning)
        if hover==self.hover_key: return
        self.clear_preview()
        self.hover_key=hover
        if loc is None: return
        if loc not in self.seen:
            self.status.config(text='Неизведанные земли')
            return
        game=self.game
        text=TERRAIN[game.tiles[loc]][0]
        for marker in game.team_markers(self.map_player()):
            if tuple(marker['pos'])==loc:
                text+=f"  ·  {TACTICAL_MARKERS[marker['kind']][0]} (игрок {marker['player']+1})"
                break
        point=game.control_point(loc)
        if point:
            name,_,_,bonus=CONTROL_POINTS[point['kind']]
            text+=f' · {name} · {bonus}'
        if list(loc) in game.sites: text+=' · Руины: войди отрядом, чтобы получить 20 золота'
        if self.placement:
            self.status.config(text='Размещение: щёлкни по золотой клетке · Esc для отмены')
            return
        mission_point=next((point for point in game.mission_points if tuple(point['pos'])==loc),None)
        if mission_point:
            text+=f" · {mission_point['name']}"+(' · цель выполнена' if mission_point['done'] else '')
        city=self.map_cities.get(loc)
        unit=self.map_units.get(loc)
        if city:
            text+=f"  ·  {city['name']}"
            if loc in self.visible: text+=f" {city['hp']}/{game.max_hp(city)}"
        if unit:
            name='Обоз' if unit['id'] in game.mission_units else TROOPS[unit['kind']][0]
            text+=f"  ·  {name} {unit['hp']}/{TROOPS[unit['kind']][1]}"
        obj=self.object()
        if planning and obj and 'kind' in obj and obj['p']==game.active and not self.busy:
            plan=game.travel_plan(obj,loc)
            if plan:
                self.paint_route(obj,plan,'route')
                text+=f'  ·  Прибытие: {plan[-1][1]+1}-й ход маршрута  ·  Shift+ПКМ'
            else:
                text+='  ·  Маршрут недоступен'
            self.status.config(text=text)
            return
        if obj and 'kind' in obj and loc in self.visible and self.preview_label is not None and not self.busy:
            hit=game.combat_result(obj,loc)
            if hit:
                target,damage,reply,remaining,attacker_hp,capture=hit
                label=TROOPS[target['kind']][0] if 'kind' in target else target['name']
                text+=f'  ·  Урон {damage}  /  ответ {reply}'
                outcomes=[]
                if not remaining:
                    outcomes.append('Цель уничтожена')
                if not attacker_hp:
                    outcomes.append('Ваш отряд погибнет')
                if capture:
                    outcomes.append('Город будет захвачен')
                elif 'kind' not in target and target['hp']<=damage:
                    outcomes.append('Город останется с 1 ОЗ')
                target_hp=f'{target["hp"]} → {remaining}'
                self.preview_label.config(text=f'{label}\nУрон {damage} · ответ {reply}\n'
                                                f'Здоровье цели: {target_hp}\n'
                                                f'Ваш отряд: {obj["hp"]} → {attacker_hp}'
                                                + ('\n'+' · '.join(outcomes) if outcomes else ''),fg=RED)
            elif loc in self.route_parents:
                route=[loc]
                while route[-1] in self.route_parents:
                    route.append(self.route_parents[route[-1]])
                points=[coordinate for cell in reversed(route) for coordinate in self.center(cell)]
                self.canvas.create_line(*points,fill='#d4e6cf',width=2,dash=(5,4),
                                        arrow='last',arrowshape=(7,8,3),tags='route')
                cost=self.move_costs[loc]
                self.preview_label.config(text=f'Маршрут · цена {cost}\nОстанется движения: {obj["mp"]-cost}',fg=BLUE)
            if obj['kind']=='settler' and obj['id'] not in game.mission_units and (loc in self.move_costs or loc==tuple(obj['pos'])):
                self.preview_label.config(text=self.settlement_hint(obj,loc),fg=BLUE)
        self.status.config(text=text)

    def settlement_hint(self,unit,pos):
        game=self.game
        if not vision_area(*pos,2,game.width,game.height).intersection(game.tiles).issubset(self.seen):
            return 'Разведайте окрестности, чтобы оценить место для города.'
        problem=game.settlement_problem(pos)
        if problem:
            return problem
        food,production,gold,science=game.settlement_forecast(unit['p'],pos)
        lines=[f"Урожай {food['harvest']} · еда {food['balance']:+d} за ход",
               f'Производство {production} · золото {gold} · наука {science}']
        if food['turns'] is not None:
            lines.append(f"Первый рост через {food['turns']} ход.")
        water=sum(game.tiles[cell]=='water' for cell in game.neighbors(pos))
        if water:
            lines.append(f'Пристань: +{min(3,water)} еды и +2 золота')
        mountains=sum(game.tiles[cell]=='mountain' for cell in game.neighbors(pos))
        if mountains:
            lines.append(f'Рудник: +{min(3,mountains)} пр-ва, +1 золото')
        return '\n'.join(lines)

    def zoom_center(self,direction):
        point=SimpleNamespace(x=self.canvas.winfo_width()/2,y=self.canvas.winfo_height()/2)
        self.zoom(point,direction)

    def zoom(self,e,direction=None):
        old=self.radius
        direction=direction if direction is not None else (1 if e.delta>0 else -1)
        self.radius=max(13,min(40,self.radius+2*direction))
        if self.radius==old: return
        factor=self.radius/old
        self.pan=[e.x-(e.x-self.pan[0])*factor,e.y-(e.y-self.pan[1])*factor]
        self.draw_map()

    def pan_start(self,e):
        self.drag=(e.x,e.y)

    def move_map(self,dx,dy):
        self.pan[0]+=dx
        self.pan[1]+=dy
        self.canvas.move('all',dx,dy)
        self.hover_key=None
        self.draw_minimap_view()

    def pan_move(self,e):
        x,y=self.drag
        self.drag=(e.x,e.y)
        self.move_map(e.x-x,e.y-y)

    def clear(self):
        self.placement=None
        self.selected=None
        if self.game: self.draw()
    def choose_city(self,cid):
        self.placement=None
        self.selected=('city',cid)
        self.draw()
    def ready_units(self):
        return [unit for unit in self.game.units if unit['p']==self.game.active and unit['mp']>0 and not unit.get('waiting') and not unit.get('destination')]

    def next_unit(self):
        if not self.game or self.busy: return 'break'
        self.placement=None
        units=self.ready_units()
        if units:
            ids=[u['id'] for u in units]; uid=self.selected[1] if self.selected else None
            i=(ids.index(uid)+1)%len(ids) if uid in ids else 0; u=units[i]; self.selected=('unit',u['id'])
            self.focus_tile(u['pos']); self.draw()
        return 'break'

    def economy(self,city_id=None):
        if not self.game or self.busy:
            return
        win=self.dialog('Экономика державы',910,625)
        if win is None:
            return
        game=self.game
        player=self.map_player()
        forecast=game.economy_forecast(player)
        food=forecast['food_by_city'].values()
        food_start=sum(plan['stock'] for plan in food)
        food_end=sum(plan['after'] for plan in food)
        self.metrics(win,(('Казна после хода',forecast['balance']),
                          ('Запас еды',f'{food_start} → {food_end}'),
                          ('Содержание',forecast['due'])))
        layout=tk.Frame(win,bg=PANEL)
        layout.pack(fill='both',expand=True,padx=16,pady=14)
        navigation=tk.Frame(layout,bg=INK)
        navigation.pack(side='left',fill='y',padx=(0,12))
        options=tk.Listbox(navigation,bg=INK,fg=TEXT,selectbackground='#24535a',selectforeground=TEXT,
                           width=23,font=(self.font,10),highlightthickness=0,borderwidth=0,
                           activestyle='none',exportselection=False)
        options.pack(fill='both',expand=True)
        content=tk.Frame(layout,bg=CARD)
        content.pack(side='left',fill='both',expand=True)
        reader=tk.Text(content,bg=CARD,fg=TEXT,font=(self.font,11),wrap='word',padx=16,pady=12,
                       relief='flat',state='disabled',spacing3=5)
        reader.pack(fill='both',expand=True)
        reader.tag_configure('title',foreground=GOLD,font=(self.font,16,'bold'),spacing3=14)
        reader.tag_configure('line',foreground=BLUE,font=(self.font,11,'bold'))
        numbers=forecast['cities']
        options.insert('end','Прогноз на конец хода','Движение казны')
        for city,*_ in numbers:
            options.insert('end',city['name'])

        def line(title,message):
            reader.insert('end',title+'\n','line')
            reader.insert('end',message+'\n\n')

        def show_summary():
            line('Казна',f"{forecast['treasury']} + {forecast['income']} − {forecast['expense']} = {forecast['balance']}")
            if forecast['crossings']:
                line('Переправы',f"+{forecast['crossings']} золота в общем доходе")
            if forecast['shortfall']:
                line('Роспуск',f"Отрядов: {forecast['shortfall']}")
            harvest=sum(row[1] for row in numbers)
            population=sum(plan['consumption'] for plan in food)
            spent=sum(plan['spent'] for plan in food)
            line('Еда',f"Урожай {harvest} · Потребление {population} · Рост {spent}")
            production=sum(row[3] for row in numbers)
            assigned=sum(game.forecast_production(row[0],row[3]) for row in numbers)
            line('Производство',f'В заказах {assigned} из {production}')
            line('Наука',f"+{sum(row[5] for row in numbers)}")

        def show_ledger():
            reader.insert('end','Движение казны\n','title')
            entries=game.economy_log[player]
            if not entries:
                reader.insert('end','Нет операций.')
                return
            for entry in reversed(entries):
                label=f"Ход {entry['turn']} · {entry['description']}"
                message=f"+{entry['income']} доход · −{entry['expense']} расход · остаток {entry['balance']} золота"
                resources=entry['resources']
                if resources:
                    food_line=f"Еда {resources['food']} (+{resources['growth']} в запасы)" if 'growth' in resources else (
                        f"Урожай {resources['food']} · потребность {resources['food_used']} · "
                        f"на рост {resources['food_spent']} · жителей +{resources['population_growth']} · запас {resources['food_change']:+d}")
                    message+=(f"\n{food_line} · "
                              f"производство {resources['assigned']}/{resources['production']} · наука +{resources['science']}"
                              f"\nСодержание: {resources['units']} отрядов, начислено {resources['due']} золота.")
                    if resources.get('shortfall'):
                        message+=f" Распущено отрядов: {resources['shortfall']}."
                line(label,message)

        def show_city(index):
            city,food,growth,production,gold,science=numbers[index]
            reader.insert('end',city['name']+'\n','title')
            for label,parts in game.yield_sources(city).items():
                additions=' + '.join(f'{name} {amount}' for name,amount in parts if amount)
                total=sum(amount for _,amount in parts)
                line(label,additions+f' = {total} за ход')
            plan=forecast['food_by_city'][city['id']]
            line('Запас еды и рост',
                 f"Урожай {food} − жители {plan['consumption']} = {growth:+d} за ход. "
                 f"Текущий запас {plan['stock']}, порог роста {plan['threshold']}. "
                 +self.food_outcome(plan))
            order=city['queue']
            if order:
                name=TROOPS[order][0] if order in TROOPS else BUILDINGS[order][0]
                cost=game.cost(order)
                progress=city['progress']
                line('Производство',
                     f'{name}: {progress}/{cost}, +{production} за ход. '
                     f'Ускорение сейчас: max(0, {cost} − {progress}) × 2 = {game.rush_price(city)} золота.')
            else:
                line('Производство','Заказ не выбран. Производство за этот ход не уйдёт в запас.')

        def render(event=None):
            selected=options.curselection()
            if not selected:
                return
            reader.config(state='normal')
            reader.delete('1.0','end')
            index=selected[0]
            if index==0:
                show_summary()
            elif index==1:
                show_ledger()
            else:
                show_city(index-2)
            reader.config(state='disabled')
            reader.yview_moveto(0)

        start=next((i+2 for i,(city,*_) in enumerate(numbers) if city['id']==city_id),0)
        options.selection_set(start)
        options.activate(start)
        options.bind('<<ListboxSelect>>',render)
        options.focus_set()
        render()

    def journal(self):
        if not self.game or self.busy:
            return
        win=self.dialog('События хода',780,530)
        if win is None:
            return
        player=self.map_player()
        previous=self.game.event_cursor[player]
        events=self.game.events_for(player)
        if events:
            self.game.event_cursor[player]=events[0]['id']
            self.refresh_journal_button()
        content=tk.Frame(win,bg=PANEL)
        content.pack(fill='both',expand=True,padx=16,pady=(14,8))
        if not events:
            self.label(content,'Пока нет событий',13,MUTED,True)
            return
        listing=tk.Listbox(content,bg=INK,fg=TEXT,selectbackground='#24535a',selectforeground=TEXT,
                           font=(self.font,11),relief='flat',highlightthickness=0,activestyle='none',
                           exportselection=False)
        listing.pack(fill='both',expand=True)
        for event in events:
            marker='●  ' if event['id']>previous else '    '
            listing.insert('end',f'{marker}Ход {event["turn"]} · {event["kind"]} · {event["text"]}')
        detail=self.label(win,events[0]['text'],11,MUTED)
        detail.config(wraplength=650)
        listing.selection_set(0)
        listing.activate(0)

        def current():
            choice=listing.curselection()
            return events[choice[0]] if choice else None

        def update(event=None):
            selected=current()
            detail.config(text=selected['text'] if selected else '')
            jump_button.config(state='normal' if selected and selected['pos'] is not None else 'disabled')

        def jump(event=None):
            selected=current()
            if selected and selected['pos'] is not None:
                win.destroy()
                pos=tuple(selected['pos'])
                self.focus_tile(pos)
                canvas=self.canvas
                canvas.delete('event_marker')
                marker=canvas.create_polygon(self.polygon(pos,2),fill='',outline=GOLD,width=3,tags='event_marker')
                self.root.after(1400,lambda:canvas.delete(marker) if canvas.winfo_exists() else None)
                self.status.config(text=selected['text'])
            return 'break'

        jump_button=self.button(win,'Показать на карте',jump,True)
        jump_button.pack_configure(pady=(4,14))
        listing.bind('<<ListboxSelect>>',update)
        listing.bind('<Return>',jump)
        listing.bind('<Double-Button-1>',jump)
        listing.focus_set()
        update()

    def refresh_journal_button(self):
        player=self.map_player()
        seen=self.game.event_cursor[player]
        count=sum(event['id']>seen for event in self.game.events_for(player))
        text=f'События · +{count} · F3' if count else 'События · F3'
        self.journal_button.config(text=text,state='disabled' if self.busy else 'normal')

    def illustrated_icon(self,parent,kind,accent):
        icon=tk.Canvas(parent,width=54,height=54,bg=INK,highlightthickness=0)
        icon.create_polygon(27,4,48,15,48,39,27,50,6,39,6,15,fill=CARD,outline=accent)
        if kind=='city':
            icon.create_polygon(13,39,13,21,18,21,18,26,22,26,22,15,27,15,27,19,31,19,31,15,36,15,
                                36,26,41,26,41,21,46,21,46,39,fill=accent,outline='')
            icon.create_rectangle(26,30,33,39,fill=INK,outline='')
        elif kind=='research':
            icon.create_oval(13,20,41,34,outline=accent,width=2)
            icon.create_oval(20,13,34,41,outline=accent,width=2)
            icon.create_oval(24,24,30,30,fill=accent,outline='')
        else:
            glyph={'warrior':'В','scout':'Р','archer':'Л','rider':'К','catapult':'Т','guard':'Г','settler':'П'}[kind]
            icon.create_polygon(16,16,38,16,37,33,27,41,17,33,fill=accent,outline='')
            icon.create_text(27,27,text=glyph,fill=INK,font=(self.font,13,'bold'))
        return icon

    def show_on_map(self,window,kind,obj):
        self.placement=None
        window.destroy()
        self.selected=(kind,obj['id'])
        self.focus_tile(obj['pos'])
        self.draw()

    def empire(self):
        if not self.game or self.busy:
            return
        win=self.dialog('Держава',880,590)
        if win is None:
            return
        game=self.game
        player=self.map_player()
        numbers=game.economy_forecast(player)
        cities=numbers['cities']
        units=[unit for unit in game.units if unit['p']==player]
        tabs=tk.Frame(win,bg=PANEL)
        tabs.pack(fill='x',padx=16,pady=(12,4))
        kind=tk.StringVar(value='city')
        order=tk.StringVar(value='food')
        for key,title in (('city',f'Города  {len(cities)}'),('unit',f'Отряды  {len(units)}')):
            tk.Radiobutton(tabs,text=title,variable=kind,value=key,indicatoron=False,command=lambda:render(),
                           bg=CARD,fg=TEXT,selectcolor='#275258',activebackground='#275258',activeforeground=TEXT,
                           font=(self.font,10,'bold'),relief='flat',padx=15,pady=7).pack(side='left',padx=(0,6))
        sort=tk.Button(tabs,text='Сначала дефицит',bg=INK,fg=MUTED,relief='flat',activebackground=CARD,activeforeground=TEXT,
                       command=lambda:toggle_sort(),padx=12,pady=7)
        sort.pack(side='right')
        content=self.scroll_area(win)

        def toggle_sort():
            order.set('production' if order.get()=='food' else 'food')
            sort.config(text='Скоро готово' if order.get()=='production' else 'Сначала дефицит')
            render()

        def card(kind_key,obj,title,detail,badges):
            row=tk.Frame(content,bg=CARD)
            row.pack(fill='x',padx=(0,5),pady=4)
            self.illustrated_icon(row,kind_key,NATIONS[player][1]).pack(side='left',padx=10,pady=9)
            open_button=self.button(row,'На карте',lambda:self.show_on_map(win,'city' if kind_key=='city' else 'unit',obj))
            open_button.config(bg=INK)
            open_button.pack_forget()
            open_button.pack(side='right',padx=12)
            info=tk.Frame(row,bg=CARD)
            info.pack(side='left',fill='both',expand=True,pady=5)
            self.label(info,title,12,TEXT,True).pack_configure(padx=0,pady=(2,0))
            tags=tk.Frame(info,bg=CARD)
            tags.pack(fill='x',pady=3)
            for text,color in badges:
                tk.Label(tags,text=text,bg=INK,fg=color,font=(self.font,9,'bold'),padx=7,pady=3
                         ).pack(side='left',padx=(0,5))
            self.label(info,detail,9,MUTED).pack_configure(padx=0,pady=(0,4),fill='x')
            def open_card(_event):
                if kind_key=='city':
                    win.destroy()
                    self.city_overview(obj)
                else:
                    open_button.invoke()
            row.bind('<Double-Button-1>',open_card)
            info.bind('<Double-Button-1>',open_card)

        def turns_left(row):
            city,_,_,production,*_=row
            key=city['queue']
            return max(0,(game.cost(key)-city['progress']+production-1)//production) if key else None

        def render():
            for child in content.winfo_children():
                child.destroy()
            content.master.yview_moveto(0)
            if kind.get()=='unit':
                sort.config(state='disabled')
                if not units:
                    self.label(content,'У державы пока нет отрядов.',11,MUTED)
                for unit in units:
                    name,maxhp,_,moves,*_=TROOPS[unit['kind']]
                    detail=unit.get('route_notice') or ('Следует маршруту' if unit.get('destination') else 'Ждёт' if unit.get('waiting') else 'Готов к приказу' if unit['mp'] else 'Ход завершён')
                    card(unit['kind'],unit,name,detail,((f"ОЗ {unit['hp']}/{maxhp}",GREEN),(f"Ход {unit['mp']}/{moves}",BLUE)))
                return
            sort.config(state='normal')
            if not cities:
                self.label(content,'У державы пока нет городов.',11,MUTED)
            rows=sorted(cities,key=lambda row:(row[2],row[0]['name'])) if order.get()=='food' else sorted(
                cities,key=lambda row:(turns_left(row) is None,turns_left(row) or 0,row[0]['name']))
            for row in rows:
                city,_,balance,production,*_=row
                key=city['queue']
                plan=numbers['food_by_city'][city['id']]
                growth='Рост: предел' if plan['at_capacity'] else (f"Рост: {plan['turns']} ход." if plan['turns'] else 'Рост: пауза')
                detail='Без заказа'
                if key:
                    label=TROOPS[key][0] if key in TROOPS else BUILDINGS[key][0]
                    count=turns_left(row)
                    detail=f'{label} · {count} ход.' if count else f'{label} · готово'
                card('city',city,('★ ' if city.get('capital') else '')+city['name'],detail,
                     ((f"Жители {city['pop']}",TEXT),(f'Еда {balance:+}',RED if balance<0 else GREEN),
                      (growth,MUTED),(f'Пр-во +{production}',BLUE)))
        render()

    def active_dialog(self):
        return self.modal is not None and self.modal.winfo_exists()

    def game_key(self,event,callback):
        if event.widget.winfo_toplevel()!=self.root:
            return
        if self.active_dialog():
            if callback==self.clear:
                self.modal.destroy()
                return 'break'
            return
        if callback==self.end and isinstance(event.widget,(tk.Button,tk.Checkbutton,tk.Radiobutton)):
            return
        callback()
        return 'break'

    def dialog(self,title,width=520,height=610):
        if self.active_dialog():
            self.modal.lift()
            return None
        self.root.update_idletasks()
        previous=self.root.focus_get()
        win=tk.Frame(self.content,bg=PANEL,highlightthickness=2,highlightbackground='#386765')
        self.modal=win

        def fit(event=None):
            available_w=self.content.winfo_width()
            available_h=self.content.winfo_height()
            if available_w>1 and available_h>1:
                win.place(relx=.5,rely=.5,anchor='center',width=min(width,available_w-44),
                          height=min(height,available_h-40))

        def on_destroy(event):
            if event.widget!=win:
                return
            self.modal=None
            if self.content.winfo_exists():
                self.content.unbind('<Configure>',resize_binding)
            if previous is not None and previous.winfo_exists():
                previous.focus_set()
            else:
                self.root.focus_set()

        win.bind('<Destroy>',on_destroy,add='+')
        resize_binding=self.content.bind('<Configure>',fit,add='+')
        header=tk.Frame(win,bg=INK)
        header.pack(fill='x')
        tk.Frame(header,bg=GOLD,width=4).pack(side='left',fill='y')
        tk.Label(header,text=title,bg=INK,fg=TEXT,font=(self.font,17,'bold')).pack(side='left',padx=16,pady=12)
        tk.Button(header,text='×',command=win.destroy,bg=CARD,fg=TEXT,activebackground='#275258',
                  activeforeground=TEXT,relief='flat',padx=12,pady=5,cursor='hand2').pack(side='right',padx=12,pady=8)
        self.root.update_idletasks()
        fit()
        win.lift()
        win.grab_set()
        win.focus_set()

        def register_shortcuts(widget):
            for child in widget.winfo_children():
                tags=child.bindtags()
                if str(win) not in tags:
                    child.bindtags((*tags[:2],str(win),*tags[2:]))
                register_shortcuts(child)

        self.root.after_idle(lambda:register_shortcuts(win) if win.winfo_exists() else None)
        return win

    def scroll_area(self,parent):
        area=tk.Frame(parent,bg=PANEL)
        area.pack(fill='both',expand=True,padx=12,pady=(4,12))
        canvas=tk.Canvas(area,bg=PANEL,highlightthickness=0)
        canvas.scroll_surface=True
        if self.active_dialog():
            self.modal.page_surface=canvas
        canvas.pack(side='left',fill='both',expand=True)
        inner=tk.Frame(canvas,bg=PANEL)
        card=canvas.create_window(0,0,window=inner,anchor='nw')
        inner.bind('<Configure>',lambda event:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda event:canvas.itemconfigure(card,width=event.width))
        return inner

    def production(self,city):
        if self.busy or self.game.winner is not None or city['p']!=self.game.active:
            return
        self.placement=None
        win=self.dialog('Производство · '+city['name'],790,575)
        if win is None:
            return
        game=self.game
        fixed=tk.Frame(win,bg=PANEL)
        fixed.pack(fill='x',padx=16,pady=8)
        controls=tk.Frame(fixed,bg=PANEL)
        controls.pack(side='right',padx=(8,0))
        listing=tk.Listbox(fixed,height=4,bg=INK,fg=TEXT,selectbackground=CARD,highlightthickness=0,
                           exportselection=False,font=(self.font,10))
        listing.pack(side='left',fill='both',expand=True)
        notice=self.label(win,'Сроки при текущем производстве',9,MUTED)
        frame=self.scroll_area(win)
        for col in range(2):
            frame.columnconfigure(col,weight=1,uniform='orders')

        def title(key):
            return TROOPS[key][0] if key in TROOPS else BUILDINGS[key][0]

        def refresh(select=0):
            listing.delete(0,'end')
            schedule=game.production_schedule(city)
            if not schedule:
                listing.insert('end','Нет активного заказа')
            for index,(key,progress,turn) in enumerate(schedule):
                prefix=f'{index}.' if index else '▶'
                saved=f' · {progress}/{game.cost(key)}' if progress or not index else ''
                eta=f' · через {turn} ход.' if turn is not None else ''
                listing.insert('end',f'{prefix} {title(key)}{saved}{eta}')
            listing.selection_set(min(select,listing.size()-1))
            listing.see(min(select,listing.size()-1))
            self.draw()

        def edit(step=None):
            entries=listing.curselection()
            if not entries:
                return
            row=entries[0]
            if row==0 and step is None:
                orders=city.get('orders',[])
                next_order=orders.pop(0) if orders else None
                game.set_queue(city['id'],next_order)
            elif row==1 and step==-1:
                start_now()
                return
            elif row>0:
                game.edit_orders(city,row-1,step)
            refresh(row if step is None else max(1,row+step))

        def start_now(key=None,index=None):
            if key is None:
                entries=listing.curselection()
                if not entries or entries[0]==0:
                    return
                index=entries[0]-1
                key=city['orders'][index]
            if game.prioritize_order(city,key,index):
                notice.config(text='Активный заказ: '+title(key))
                refresh()
            else:
                notice.config(text='Этот заказ уже активен или недоступен.')

        def add(key):
            added=game.enqueue_order(city,key)
            notice.config(text='В очереди: '+title(key) if added else 'Этот заказ уже есть или недоступен.')
            refresh(listing.size() if added else 0)

        self.button(controls,'Начать сейчас',start_now,True).pack_configure(pady=1,padx=0)
        for text,step in (('↑ Выше',-1),('↓ Ниже',1),('Убрать',None)):
            self.button(controls,text,lambda step=step:edit(step)).pack_configure(pady=1,padx=0)
        for index,key in enumerate(game.available(game.active)+game.building_options(city)):
            troop=key in TROOPS
            effect=f'Сила {TROOPS[key][2]} · Ход {TROOPS[key][3]}' if troop else BUILDINGS[key][2]
            tile=tk.Frame(frame,bg=CARD)
            tile.grid(row=index//2,column=index%2,sticky='nsew',padx=3,pady=3)
            self.illustrated_icon(tile,key if troop else 'city',BLUE).pack(side='left',padx=6,pady=4)
            tk.Button(tile,text='Сейчас',command=lambda key=key:start_now(key),bg=INK,fg=BLUE,relief='flat',
                      activebackground='#24535a',activeforeground=TEXT,padx=5).pack(side='right',padx=3)
            tk.Button(tile,text=f'+  {title(key)}\n{game.cost(key)} пр. · {effect}',command=lambda key=key:add(key),
                      bg=CARD,fg=TEXT,relief='flat',activebackground='#24535a',activeforeground=TEXT,
                      font=(self.font,9),anchor='w',justify='left',wraplength=205,padx=4,pady=4
                      ).pack(side='left',fill='both',expand=True)
        refresh()

    def reserve(self,city):
        if self.busy or self.game.winner is not None or city['p']!=self.game.active:
            return
        if not self.game.deployment_tile(city):
            self.status.config(text='Нет свободной клетки для размещения.')
            return
        win=self.dialog('Резерв · '+city['name'],430,380)
        if win is None:
            return
        frame=self.scroll_area(win)

        def choose(index):
            win.destroy()
            self.placement=(city,index)
            self.focus_tile(city['pos'])
            self.draw()
            self.status.config(text='Выберите золотую клетку · Esc отменяет размещение')

        for index,key in enumerate(city.get('reserve',[])):
            self.button(frame,f'{index+1}. {TROOPS[key][0]}',lambda index=index:choose(index))

    def research(self):
        if self.busy or not self.game or self.game.winner is not None:
            return
        win=self.dialog('Дерево исследований',1180,820)
        if win is None:
            return
        game=self.game
        p=game.active
        player=game.players[p]
        rate=sum(game.yields(city)[3] for city in game.owned(p))
        toolbar=tk.Frame(win,bg=PANEL)
        toolbar.pack(fill='x',padx=14,pady=5)
        active_badge=self.badge(toolbar,'',GOLD)
        self.badge(toolbar,f'Наука +{rate}/ход',BLUE)

        footer=tk.Frame(win,bg=PANEL)
        footer.pack(side='bottom',fill='x',padx=14,pady=(0,8))
        queue_panel=tk.Frame(footer,bg=PANEL)
        queue_panel.pack(side='right',padx=(10,0))
        tk.Label(queue_panel,text='Очередь · сроки при текущей науке',bg=PANEL,fg=MUTED,font=(self.font,9,'bold')).pack(anchor='w')
        listing=tk.Listbox(queue_panel,height=6,width=38,bg=INK,fg=TEXT,highlightthickness=0,
                           exportselection=False,font=(self.font,9),selectbackground=CARD)
        listing.pack(fill='x')
        queue_tools=tk.Frame(queue_panel,bg=PANEL)
        queue_tools.pack(fill='x',pady=4)
        for title,cmd in (('↑',lambda:move(-1)),('↓',lambda:move(1)),
                          ('Сейчас',lambda:activate()),('Убрать',lambda:remove())):
            tk.Button(queue_tools,text=title,command=cmd,bg=CARD,fg=TEXT,relief='flat',padx=7
                      ).pack(side='left',padx=(0,3))
        queue_note=tk.Label(queue_panel,text='',bg=PANEL,fg=RED,font=(self.font,8),wraplength=220,justify='left')
        queue_note.pack(anchor='w')
        info=tk.Frame(footer,bg=CARD)
        info.pack(side='left',fill='both',expand=True)
        description=self.label(info,'',10,TEXT,True)
        description.config(wraplength=520)
        prerequisite=self.label(info,'',9,MUTED)
        prerequisite.config(wraplength=520)
        options=tk.Frame(info,bg=CARD)
        options.pack(fill='x',padx=10)
        now=tk.Button(options,text='Изучать сейчас',command=lambda:change(False),bg=INK,fg=TEXT,relief='flat',padx=8)
        now.pack(side='left',padx=4)
        append=tk.Button(options,text='+ В очередь',command=lambda:change(True),bg=GOLD,fg=INK,relief='flat',padx=8)
        append.pack(side='left',padx=4)
        frame=self.scroll_area(win)
        diagram=tk.Canvas(frame,bg=INK,width=880,height=520,highlightthickness=0)
        diagram.pack(fill='x')
        selected=player['research'] or 'bows'
        nodes={}
        positions={}

        def depth(key):
            return 1+max((depth(req) for req in TECHS[key][2]),default=0)

        y=6
        for branch,keys in TECH_BRANCHES:
            diagram.create_text(12,y+9,text=branch.upper(),fill=BLUE,anchor='w',font=(self.font,9,'bold'))
            y+=24
            columns={}
            for key in keys:
                tier=depth(key)
                row=columns.get(tier,0)
                columns[tier]=row+1
                positions[key]=(14+(tier-1)*218,y+row*42)
            y+=max(columns.values())*42+9
        diagram.config(height=y)

        for key,(x,y) in positions.items():
            if key=='future':
                continue
            for source in TECHS[key][2]:
                sx,sy=positions[source]
                middle=x-10
                diagram.create_line(sx+185,sy+17,middle,sy+17,middle,y+17,x,y+17,
                                    fill='#3d666c',arrow='last')

        for key,(x,y) in positions.items():
            def select(key=key):
                nonlocal selected
                selected=key
                refresh()
            node=tk.Button(diagram,command=select,wraplength=181,justify='left',anchor='w',
                           font=(self.font,8),relief='flat',bd=0,activebackground='#24535a',activeforeground=TEXT)
            diagram.create_window(x,y,anchor='nw',window=node,width=185,height=34)
            nodes[key]=node

        def refresh(row=0):
            queue=player.get('research_queue',[])
            current=player['research']
            known=set(player['tech'])
            planned=known|{current}|set(queue)
            schedule=game.research_schedule(p,rate)
            if current:
                eta=schedule[0][2]
                active_badge.config(text=f'{TECHS[current][0]} · {player["science"]}/{TECHS[current][1]}'
                                         + (f' · {eta} ход.' if eta is not None else ''))
            else:
                active_badge.config(text='Выберите исследование')
            listing.delete(0,'end')
            if not schedule:
                listing.insert('end','Нет активного исследования')
            for index,(key,progress,turn) in enumerate(schedule):
                prefix=f'{index}.' if index else '▶'
                saved=f' · {progress}/{TECHS[key][1]}' if progress and index else ''
                eta=f' · {turn} ход.' if turn is not None else ''
                listing.insert('end',f'{prefix} {TECHS[key][0]}{saved}{eta}')
            row=min(row,len(queue))
            listing.selection_set(row)
            listing.see(row)
            for key,node in nodes.items():
                marker,color=('✓',GREEN) if key in known else ('▶',GOLD) if key==current else (
                    (str(queue.index(key)+1),BLUE) if key in queue else ('·',TEXT if set(TECHS[key][2])<=known else MUTED))
                node.config(text=f'{marker}  {TECHS[key][0]} · {TECHS[key][1]}',fg=color,bg='#275258' if key==selected else CARD)
            name,cost,requires,effect=TECHS[selected]
            description.config(text=f'{name} · {cost} науки\n{effect}')
            missing=[TECHS[req][0] for req in requires if req not in known]
            prereq='Требуется: '+(', '.join(missing) if selected!='future' else 'все остальные технологии') if missing else ''
            prerequisite.config(text=prereq)
            now.config(state='normal' if selected!=current and selected not in known and not missing else 'disabled')
            append.config(state='normal' if selected not in planned and set(requires)<=planned else 'disabled')

        def change(queued):
            if queued:
                game.enqueue_research(p,selected)
            else:
                game.choose_research(p,selected)
            refresh()
            self.draw()

        def active_row():
            chosen=listing.curselection()
            return chosen[0] if chosen else 0

        def activate():
            nonlocal selected
            row=active_row()
            if not row:
                return
            selected=player['research_queue'][row-1]
            if game.choose_research(p,selected):
                queue_note.config(text='')
                refresh()
                self.draw()
            else:
                queue_note.config(text='Сначала изучите требования.')
                refresh(row)

        def move(step):
            row=active_row()
            if not row:
                return
            if row==1 and step==-1:
                activate()
            elif game.move_research(p,row-1,step):
                queue_note.config(text='')
                refresh(row+step)
            elif 1<=row+step<listing.size():
                queue_note.config(text='Этот порядок нарушает требования.')

        def remove():
            row=active_row()
            if row and game.remove_research(p,row-1):
                refresh(row)
                self.draw()

        def inspect_queue(_event):
            nonlocal selected
            row=active_row()
            key=player['research_queue'][row-1] if row else player['research']
            if key and key!=selected:
                selected=key
                refresh(row)

        listing.bind('<<ListboxSelect>>',inspect_queue)
        listing.bind('<Double-Button-1>',lambda _event:activate())
        refresh()

    def found(self,uid):
        if not self.game.found(uid): messagebox.showinfo('Основание города','До других городов должно быть минимум 3 клетки.')
        self.draw()
    def rush(self,cid):
        if not self.game.rush(cid):
            messagebox.showinfo('Покупка недоступна','Не хватает золота или нет активного заказа.',parent=self.root)
        self.draw()

    def stopped_routes(self,player):
        return [unit for unit in self.game.units if unit['p']==player and unit.get('route_notice')]

    def turn_review(self):
        if not self.game or self.busy:
            return
        win=self.dialog('Сводка хода',560,490)
        if not win:
            return
        game=self.game
        player=self.map_player()
        forecast=game.economy_forecast(player)
        issues=list(game.turn_review(player,forecast))
        routes=self.stopped_routes(player)
        header=tk.Frame(win,bg=PANEL)
        header.pack(fill='x',padx=12,pady=(8,2))
        self.badge(header,f'Ход {game.turn}',TEXT)
        self.badge(header,f"●  Казна {forecast['treasury']} → {forecast['balance']}")
        self.badge(header,f'Задач {len(issues)+len(routes)}',BLUE)
        if game.winner is None:
            def finish():
                win.destroy()
                self.end()
            self.button(win,'Завершить ход',finish,True).pack_configure(side='bottom',pady=(0,8))
        frame=self.scroll_area(win)
        if forecast['shortfall']:
            warning=tk.Frame(frame,bg=PANEL)
            warning.pack(fill='x',pady=(0,4))
            self.badge(warning,f"⚠  Роспуск: {forecast['shortfall']} отр.",RED)
        if not issues and not routes and not forecast['shortfall']:
            self.badge(frame,'✓  Можно завершать ход',GREEN)

        by_city={}
        for city,title,_detail in issues:
            row=by_city.setdefault(city['id'],{'city':city,'tags':[],'action':'На карте ›'})
            tags=row['tags']
            if title=='Дефицит еды':
                plan=forecast['food_by_city'][city['id']]
                tags.append((f"Еда {plan['balance']} · запас {plan['after']}",RED))
            elif title=='Отряд готов':
                blocked=game.deployment_tile(city) is None
                tags.append(('Нет места' if blocked else 'Отряд готов',RED if blocked else GREEN))
                if not blocked:
                    row['action']='Разместить'
            else:
                tags.append(('Без заказа',GOLD))
                if row['action']!='Разместить':
                    row['action']='Выбрать заказ'

        for row in by_city.values():
            city=row['city']
            action=row['action'] if game.winner is None else 'На карте ›'
            def open_city(city=city,action=action):
                win.destroy()
                if action=='Выбрать заказ':
                    self.production(city)
                elif action=='Разместить':
                    self.reserve(city)
                else:
                    self.focus_tile(city['pos'])
                    self.choose_city(city['id'])
            self.summary_card(frame,'★' if city.get('capital') else '▦',city['name'],row['tags'],open_city,action)
        for unit in routes:
            self.summary_card(frame,'↱',TROOPS[unit['kind']][0],((unit['route_notice'],BLUE),),
                              lambda unit=unit:self.show_on_map(win,'unit',unit),'К отряду')

    def end(self,timed=False):
        if not self.game or self.busy or self.active_dialog() or self.game.winner is not None: return
        forecast=self.game.economy_forecast(self.game.active)
        if not timed and forecast['shortfall'] and not messagebox.askyesno(
                'Не хватает золота',
                f"Если завершить ход, содержание обнулит казну. Будет распущено отрядов: {forecast['shortfall']}.\n\n"
                'Завершить ход?',parent=self.root):
            return
        self.placement=None; self.selected=None; self.game.seconds_left=self.game.timer; self.game.end_turn(); self.autosave(); self.run_ai()

    def run_ai(self,write_autosave=True):
        if not self.game: return
        if self.game.active>=self.game.humans and self.game.winner is None:
            if not self.busy:
                self.busy=True
                self.draw()
            self.root.after(10,self.ai_step,write_autosave)
        else:
            previous_player=self.view_player
            self.busy=False; self.draw()
            if self.game.timer: self.clock.config(text=f'{getattr(self.game,"seconds_left",self.game.timer)} с')
            if write_autosave: self.autosave(show=True)
            if self.view_player!=previous_player and self.game.winner is None:
                self.focus_capital()
            if self.game.humans==2 and self.game.winner is None: self.status.config(text=f'Передайте управление: {NATIONS[self.game.active][0]}')

    def ai_step(self,write_autosave=True):
        self.game.ai(); self.run_ai(write_autosave)

    def write_save(self,name):
        SAVE.mkdir(parents=True,exist_ok=True)
        destination=SAVE/name
        temporary=destination.with_suffix('.tmp')
        try:
            self.game.save(temporary)
            os.replace(temporary,destination)
        finally:
            temporary.unlink(missing_ok=True)

    def save_feedback(self,message):
        notice=self.save_notice
        if self.save_notice_job is not None:
            self.root.after_cancel(self.save_notice_job)

        def fade(index=0):
            shades=('#f3cf83','#d5c495','#96aaad','#607579')
            if not notice.winfo_exists():
                self.save_notice_job=None
                return
            if index==len(shades):
                notice.config(text='')
                self.save_notice_job=None
                return
            notice.config(text='✓  '+message,fg=shades[index])
            delay=1100 if index==0 else 150
            self.save_notice_job=self.root.after(delay,fade,index+1)

        fade()

    def autosave(self,show=False):
        try:
            self.write_save(CAMPAIGN_SAVE if self.game.campaign else 'auto.json')
            if show:
                self.save_feedback('Автосохранение')
        except OSError as ex:
            self.status.config(text='Не удалось сохранить: '+str(ex))

    def save(self):
        if not self.game or self.busy or self.active_dialog(): return
        try:
            self.write_save(CAMPAIGN_SAVE if self.game.campaign else 'save.json')
            self.save_feedback('Быстрое сохранение')
        except OSError as ex:
            messagebox.showerror('Ошибка сохранения',str(ex),parent=self.root)

    def load(self,name):
        if self.busy: return
        try:
            game=Game.load(SAVE/name)
        except FileNotFoundError as ex:
            if name==CAMPAIGN_SAVE:
                self.open_campaign_start()
            else:
                messagebox.showerror('Не удалось загрузить',str(ex),parent=self.modal or self.root)
            return
        except (OSError,ValueError,KeyError,TypeError,IndexError) as ex:
            messagebox.showerror('Не удалось загрузить',str(ex),parent=self.modal or self.root)
            return
        if self.active_dialog():
            self.modal.destroy()
        self.game=game; self.selected=None; self.announced=False
        self.shell()
        self.run_ai(write_autosave=False)
        self.save_feedback('Партия загружена')

    def saves(self):
        if self.busy: return
        win=self.dialog('Сохранения',735,565)
        if win is None: return
        body=tk.Frame(win,bg=PANEL)
        body.pack(fill='both',expand=True,padx=16,pady=16)
        entries=tk.Listbox(body,bg=INK,fg=TEXT,selectbackground=CARD,selectforeground=GOLD,
                           font=(self.font,11),width=24,highlightthickness=0,relief='flat',
                           exportselection=False,activestyle='none')
        entries.pack(side='left',fill='y',padx=(0,16))
        detail=tk.Frame(body,bg=CARD)
        detail.pack(side='left',fill='both',expand=True)
        name_label=self.label(detail,'',16,GOLD,True)
        info=self.label(detail,'',11,TEXT)
        bottom=tk.Frame(detail,bg=CARD)
        bottom.pack(side='bottom',fill='x',pady=12)

        def select_index():
            chosen=entries.curselection()
            return chosen[0] if chosen else 0

        def select_entry(index):
            entries.selection_clear(0,'end')
            entries.selection_set(index)
            entries.activate(index)
            entries.see(index)
            update_details()

        records={}
        def refresh():
            records.clear()
            entries.delete(0,'end')
            for filename,label in SAVE_SLOTS:
                path=SAVE/filename
                try:
                    stamp=path.stat().st_mtime
                except FileNotFoundError:
                    entries.insert('end',f'○  {label}')
                    continue
                except OSError:
                    records[filename]=(None,0)
                    entries.insert('end',f'!  {label}')
                    continue
                try:
                    game=Game.load(path)
                    records[filename]=(game,stamp)
                    entries.insert('end',f'●  {label}')
                except (OSError,ValueError,KeyError,TypeError,IndexError):
                    records[filename]=(None,stamp)
                    entries.insert('end',f'!  {label}')

        def update_details(event=None):
            index=select_index()
            filename,title=SAVE_SLOTS[index]
            name_label.config(text=title)
            info.config(wraplength=315)
            record=records.get(filename)
            if record and record[0]:
                game,stamp=record
                mode='Удержать перевал' if game.scenario=='pass' else 'Вдвоём против ботов' if game.humans==2 else 'Одиночная игра'
                if game.scenario=='capital':
                    mode='Освободить столицу'
                if game.campaign:
                    mode=f"Акт I · {game.campaign['chapter']+1}/{len(CAMPAIGN_ORDER)} · {CAMPAIGN_MISSIONS[game.scenario][0]}"
                    mode+=' · Соло' if game.humans==1 else ' · Вдвоём'
                difficulty=' / '.join(DIFFICULTIES[level] for level in game.bot_levels)
                state='Партия завершена' if game.winner is not None else f'Ходит {NATIONS[game.active][0]}'
                info.config(text=f'Ход {game.turn}  ·  {game.width} × {game.height}\n{mode}  ·  {difficulty}\n{state}\n\nЗаписано {datetime.fromtimestamp(stamp):%d.%m.%Y в %H:%M}')
                load_button.config(state='normal')
            else:
                info.config(text='Повреждённая или недоступная запись.' if record else 'Пустой слот')
                load_button.config(state='disabled')
            fresh=filename==CAMPAIGN_SAVE and not record
            if fresh:
                info.config(text='Кампания ещё не начата. Можно начать один или вдвоём.')
            load_button.config(text='Новая кампания' if fresh else 'Загрузить партию',
                               state='normal' if fresh or (record and record[0]) else 'disabled')
            delete_button.config(state='normal' if record else 'disabled')
            write_button.config(state='normal' if self.game is not None and filename.startswith('slot_') else 'disabled')

        def open_entry(event=None):
            filename,_=SAVE_SLOTS[select_index()]
            if filename==CAMPAIGN_SAVE and filename not in records:
                self.open_campaign_start()
            elif filename in records and records[filename][0] is not None:
                if self.game is None or messagebox.askyesno(
                    'Загрузить партию','Текущая партия будет закрыта. Загрузить выбранное сохранение?',parent=self.root
                ):
                    self.load(filename)
            return 'break'

        def write_entry():
            index=select_index()
            filename,label=SAVE_SLOTS[index]
            if self.game is None or not filename.startswith('slot_'): return
            if filename in records and not messagebox.askyesno(
                'Заменить сохранение',f'Перезаписать «{label}»?',parent=self.root
            ): return
            try:
                self.write_save(filename)
            except OSError as ex:
                messagebox.showerror('Ошибка сохранения',str(ex),parent=self.root)
                return
            refresh()
            select_entry(index)
            win.destroy()
            self.save_feedback(label+' сохранён')

        def delete_entry():
            index=select_index()
            filename,label=SAVE_SLOTS[index]
            active_campaign=filename==CAMPAIGN_SAVE and self.game is not None and self.game.campaign
            question=f'Удалить «{label}» из папки saves?'
            if active_campaign:
                question+=' Текущее задание будет закрыто.'
            if filename not in records or not messagebox.askyesno('Удалить сохранение',question,parent=self.root):
                return
            try:
                (SAVE/filename).unlink(missing_ok=True)
            except OSError as ex:
                messagebox.showerror('Ошибка удаления',str(ex),parent=self.root)
                return
            if filename==CAMPAIGN_SAVE:
                if active_campaign:
                    self.game=None
                self.open_campaign_start()
            else:
                refresh()
                select_entry(index)
        delete_button=self.button(bottom,'Удалить сохранение',delete_entry)
        load_button=self.button(bottom,'Загрузить партию',open_entry,True)
        write_button=self.button(bottom,'Записать в слот',write_entry)
        entries.bind('<<ListboxSelect>>',update_details)
        entries.bind('<Double-Button-1>',open_entry)
        win.bind('<Return>',open_entry)
        refresh()
        occupied=[index for index,(key,_) in enumerate(SAVE_SLOTS) if key in records and records[key][0]]
        latest=max(occupied,key=lambda index:records[SAVE_SLOTS[index][0]][1]) if occupied else 0
        select_entry(latest)
        entries.focus_set()

    def help(self):
        win=self.dialog('База знаний',940,650)
        if win is None: return
        search_bar=tk.Frame(win,bg=PANEL)
        search_bar.pack(fill='x',padx=16,pady=(12,8))
        tk.Label(search_bar,text='Поиск',fg=MUTED,bg=PANEL,font=(self.font,10)).pack(side='left',padx=(0,10))
        query=tk.StringVar(win)
        search=tk.Entry(search_bar,textvariable=query,bg=INK,fg=TEXT,insertbackground=TEXT,
                        relief='flat',font=(self.font,12))
        search.pack(side='left',fill='x',expand=True,ipady=7)
        tk.Button(search_bar,text='Очистить',command=lambda:query.set(''),bg=CARD,fg=TEXT,relief='flat').pack(side='right',padx=(10,0))
        results_label=tk.Label(win,text='',fg=MUTED,bg=PANEL,font=(self.font,9),anchor='w')
        results_label.pack(fill='x',padx=16)
        body=tk.Frame(win,bg=PANEL)
        body.pack(fill='both',expand=True,padx=16,pady=(8,16))
        entries=tk.Listbox(body,bg=INK,fg=TEXT,selectbackground=CARD,selectforeground=GOLD,
                           font=(self.font,10),width=33,highlightthickness=0,relief='flat',
                           exportselection=False,activestyle='none')
        entries.pack(side='left',fill='y',padx=(0,12))
        reader=tk.Text(body,bg=CARD,fg=TEXT,font=(self.font,11),wrap='word',padx=16,pady=14,
                       relief='flat',highlightthickness=0,state='disabled',spacing3=4)
        reader.pack(side='left',fill='both',expand=True)
        reader.tag_configure('title',foreground=GOLD,font=(self.font,15,'bold'),spacing3=14)
        matches=[]

        def display(event=None):
            selection=entries.curselection()
            current=matches[selection[0]] if selection else None
            reader.config(state='normal')
            reader.delete('1.0','end')
            if current:
                reader.insert('end',current.title+'\n','title')
                reader.insert('end',current.body)
            else:
                reader.insert('end','Ничего не найдено\n','title')
                reader.insert('end','Попробуй другой запрос. Например: отхил, осада, наука или сейв.')
            reader.config(state='disabled')
            reader.yview_moveto(0)

        def update_results(*args):
            matches[:]=find_articles(query.get())
            entries.delete(0,'end')
            for item in matches:
                entries.insert('end',item.title)
            results_label.config(text=f'Статей: {len(matches)}')
            if matches:
                entries.selection_set(0)
                entries.activate(0)
            display()

        def focus_results(event):
            if matches:
                entries.focus_set()
            return 'break'

        query.trace_add('write',update_results)
        entries.bind('<<ListboxSelect>>',display)
        search.bind('<Down>',focus_results)
        search.bind('<Return>',focus_results)
        win.bind('<Control-f>',lambda event:(search.focus_set(),search.select_range(0,'end'),'break')[2])
        update_results()
        search.focus_set()

    def to_menu(self):
        if self.busy: return
        self.autosave(); self.game=None; self.menu()

if __name__=='__main__': App()

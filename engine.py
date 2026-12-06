"""Правила игры. Модуль не зависит от интерфейса и готов к серверной обвязке."""
import random
import json
from collections import deque
from heapq import heappop, heappush
from functools import lru_cache

W, H = 26, 18
MAP_SIZES = ((W, H), (40, 26))
DIFFICULTIES=('Лёгкая','Обычная','Сложная','Ветеран')
TACTICAL_MARKERS={
    'attack':('Цель атаки','⚑','#ff9e84'),
    'rally':('Точка сбора','◆','#f4d078'),
    'defend':('Оборона','⬟','#a6e5e8'),
}
CONTROL_POINTS={
    'crossing':('Переправа','¤','#f4d078','+3 золота в конце хода владельца отряда'),
    'tower':('Дозорная башня','▲','#9ee2e5','Обзор на 4 клетки вокруг башни'),
}
CROSSING_GOLD=3
TOWER_VISION=4
PASS_ROUNDS=20
CAPITAL_ROUNDS=22
CAPITAL_HOLD=3
CAPITAL_WAVES=(5,10,15)
CAMPAIGN_ACT='Дорога к столице'
CAMPAIGN_MISSIONS={
    'recon':('Сигнальные огни','Отправьте боевой отряд или разведчика на каждый отмеченный дозор. Достаточно побывать на клетке.',10),
    'pass':('Удержать перевал','Защитите обе крепости до конца раунда. Потеря любой крепости завершает задание.',PASS_ROUNDS),
    'convoy':('Караван на рассвете','Доведите хотя бы один обоз до отмеченного склада. Если все обозы потеряны, задание провалено.',16),
    'depot':('Отрезать снабжение','Захватите оба вражеских склада и удерживайте их одновременно.',18),
    'capital':('Освободить столицу','Захватите столицу и удержите её три полных раунда.',CAPITAL_ROUNDS),
}
CAMPAIGN_ORDER=tuple(CAMPAIGN_MISSIONS)
CAMPAIGN_SEED_OFFSETS=(2,0,3,4,1)
CAMPAIGN_AID=('supplies','archers')
CITY_CAPTURERS = {'warrior','rider','guard'}
START_GOLD = 140
CITY_BASE_GOLD = 8
CITY_BASE_PRODUCTION = 5
NATIONS = [('Аурелийский союз','#e2b65d'),('Верденская лига','#72b4bd'),('Карминская держава','#d87579'),('Иллирийские княжества','#ad93d7')]
TERRAIN = {'grass':('Равнина','#547760',1),'forest':('Лес','#3d6255',2),'hill':('Холмы','#837b62',2),'water':('Море','#244f66',99),'mountain':('Горы','#69737c',99)}
TROOPS = {'scout':('Разведчик',24,5,4,1,22,None),'warrior':('Воин',40,11,2,1,30,None),'archer':('Лучник',28,10,2,2,38,'bows'),'rider':('Конница',42,15,4,1,58,'riding'),'catapult':('Требушет',30,24,2,2,72,'siege'),'guard':('Гвардеец',58,20,2,1,80,'steel'),'settler':('Поселенец',20,0,2,1,65,None)}
TECHS = {'bows':('Стрельба из лука',35,[],'Лучники: атака на расстоянии 2 клеток.'),'farms':('Земледелие',30,[],'Каждый город получает +2 еды.'),'writing':('Письменность',40,[],'Каждый город получает +2 науки.'),'riding':('Верховая езда',65,['farms'],'Конница: быстрое наступление.'),'masonry':('Каменное дело',55,[],'Каждый город получает +2 производства.'),'trade':('Торговля',75,['writing'],'Каждый город получает +4 золота.'),'siege':('Осадное дело',95,['masonry','bows'],'Требушеты: усиленный урон по городам.'),'steel':('Сталь',130,['riding','masonry'],'Гвардейцы и +2 силы всем войскам.'),'medicine':('Медицина',100,['writing','farms'],'Лечение войск усилено на 4 ед. за ход.')}
BUILDINGS = {'farm':('Амбар',38,'+3 еды'),'forge':('Мастерская',48,'+3 производства'),'library':('Библиотека',45,'+3 науки'),'market':('Рынок',45,'+4 золота'),'walls':('Стены',55,'Укрепление города: +60 здоровья')}

BUILDINGS['pier']=('Рыбацкая пристань',42,'+1 еда за соседнюю клетку воды, максимум +3, и +2 золота')
BUILDINGS['mine']=('Горный рудник',48,'+1 производство за соседнюю гору, максимум +3, и +1 золото')

TECHS.update({
    'roads': ('Лесные тропы', 60, ['farms'], 'Лес стоит 1 очко движения вместо 2.'),
    'quarry': ('Каменоломни', 85, ['masonry'], 'Город рядом с холмом получает ещё 2 производства.'),
    'academy': ('Академии', 110, ['writing'], 'Каждый город получает ещё 3 науки.'),
    'charter': ('Городские хартии', 150, ['trade','academy'], 'Каждый город получает ещё 3 золота.'),
})
TECHS.update({
    'irrigation': ('Орошение', 68, ['farms'], '+1 еда в каждом городе.'),
    'rotation': ('Севооборот', 145, ['irrigation'], '+2 еды в городах с амбаром.'),
    'guilds': ('Гильдии', 99, ['masonry'], '+1 производство в каждом городе.'),
    'mechanics': ('Механика', 178, ['quarry','guilds'], '+2 производства с мастерской.'),
    'cartography': ('Картография', 94, ['roads'], '+1 наука в каждом городе.'),
    'printing': ('Книгопечатание', 156, ['academy'], '+2 науки с библиотекой.'),
    'banking': ('Банковское дело', 168, ['trade','guilds'], '+3 золота с рынком.'),
    'drill': ('Строевая подготовка', 79, ['bows'], '+1 сила боевым отрядам.'),
    'logistics': ('Снабжение', 154, ['drill','roads'], '+2 ОЗ к лечению отрядов в конце хода.'),
})
TECHS['future']=('Прикладная наука',120,list(TECHS),'Повторяется. Каждый уровень навсегда даёт +1 золота каждому городу.')
TECH_BRANCHES=(
    ('Еда и расселение',('farms','irrigation','rotation','roads','cartography')),
    ('Производство',('masonry','quarry','guilds','mechanics')),
    ('Наука и торговля',('writing','trade','academy','printing','charter','banking')),
    ('Войско и лечение',('bows','drill','riding','siege','steel','medicine','logistics')),
    ('Прикладная наука',('future',)),
)
def neighbors(pos, width=W, height=H):
    x,y=pos
    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),((1 if y%2 else -1),-1),((1 if y%2 else -1),1)):
        if 0<=x+dx<width and 0<=y+dy<height: yield (x+dx,y+dy)

def distance(a,b):
    aq,ar=a[0]-a[1]//2,a[1]; bq,br=b[0]-b[1]//2,b[1]
    return (abs(aq-bq)+abs(ar-br)+abs(aq+ar-bq-br))//2

@lru_cache(maxsize=4096)
def vision_area(x, y, radius, width, height):
    return frozenset(
        (xx, yy)
        for yy in range(max(0, y-radius), min(height, y+radius+1))
        for xx in range(max(0, x-radius-1), min(width, x+radius+2))
        if distance((xx, yy), (x, y)) <= radius
    )

@lru_cache(maxsize=2048)
def adjacent(pos,width,height):
    return tuple(neighbors(pos,width,height))


class Game:
    def __init__(self,humans=1,difficulty=1,seed=None,size=MAP_SIZES[1],bots=None,max_turns=180,timer=0,bot_levels=None,bot_allies=False,scenario=None,scenario_players=2):
        if scenario is not None:
            if scenario not in CAMPAIGN_MISSIONS:
                raise ValueError('Неизвестный сценарий')
            humans,bots,bot_allies,size=scenario_players,2,True,MAP_SIZES[0]
            max_turns=CAMPAIGN_MISSIONS[scenario][2]
        self.scenario=scenario
        self.campaign=None
        self.objectives=[]
        self.mission_points=[]
        self.mission_units=[]
        self.capital_capture=None
        self.markers=[]
        if size not in MAP_SIZES:
            raise ValueError('Неизвестный размер карты')
        bots=4-humans if bots is None else bots
        if humans not in (1,2) or not 1<=bots<=4-humans or max_turns<1 or timer<0:
            raise ValueError('Недопустимые параметры партии')
        levels=list(bot_levels) if bot_levels is not None else [difficulty]*bots
        if len(levels)!=bots or any(level not in range(len(DIFFICULTIES)) for level in levels):
            raise ValueError('Недопустимая сложность ботов')
        self.bot_levels=levels
        self.bot_allies=bool(bot_allies and bots>1)
        self.max_turns=max_turns
        self.timer=timer
        self.sites=[]
        self.control_points=[]
        self.width, self.height = width, height = size
        self.rng=random.Random(seed); self.humans=humans; self.difficulty=difficulty
        self.turn=1; self.active=0; self.next_id=1; self.units=[]; self.cities=[]; self.log=[]; self.winner=None
        self.events=[]
        self.event_cursor=[0,0]
        self.next_event_id=1
        self.players=[{'gold':START_GOLD,'science':0,'tech':[],'research':'bows','alive':True,'seen':[]} for _ in range(humans+bots)]
        self.economy_log=[[] for _ in self.players]
        for player in range(self.humans):
            self.add_economy_entry(player,'Стартовая казна',income=START_GOLD,balance=START_GOLD)
        self._seen=[set() for _ in self.players]
        self.tiles=self.generate_terrain()
        if self.scenario=='pass':
            self.place_pass()
        elif self.scenario=='capital':
            self.place_capital_scenario()
        elif self.scenario:
            self.place_mission(self.scenario)
        else:
            self.place_factions()
        for city in (c for c in self.cities if c.get('capital')):
            sites=[pos for pos,t in self.tiles.items() if distance(city['pos'],pos)==2
                   and TERRAIN[t][2]<99 and not self.city_at(pos) and not self.unit_at(pos)
                   and list(pos) not in self.sites]
            if sites: self.sites.append(list(self.rng.choice(sites)))
        if not self.scenario:
            self.place_control_points()
        self.message('Оснуйте империю. Сохранения: F5 / F9. Справка: F1.')
        self.update_vision()

    @classmethod
    def campaign_game(cls,seed,levels=(1,2),chapter=0,aid=None,humans=2):
        if chapter not in range(len(CAMPAIGN_ORDER)):
            raise ValueError('Неизвестное задание кампании')
        if aid not in (CAMPAIGN_AID if chapter==len(CAMPAIGN_ORDER)-1 else (None,)):
            raise ValueError('Некорректная помощь кампании')
        game=cls(scenario=CAMPAIGN_ORDER[chapter],seed=seed+CAMPAIGN_SEED_OFFSETS[chapter],
                 bot_levels=levels,scenario_players=humans)
        game.campaign={'act':1,'seed':seed,'chapter':chapter,'aid':aid}
        if aid:
            for player in range(game.humans):
                city=game.owned(player)[0]
                if aid=='supplies':
                    game.players[player]['gold']+=45
                    game.add_economy_entry(player,'Караван с перевала',income=45,balance=game.players[player]['gold'])
                else:
                    spot=game.deployment_tile(city)
                    if spot is not None:
                        game.spawn(player,'archer',spot)
            text='Каждый игрок получил 45 золота.' if aid=='supplies' else 'Каждый игрок получил лучника.'
            game.record_event('Кампания',text,None,range(game.humans))
        return game

    def advance_campaign(self,aid=None):
        if self.campaign is None or self.winner is None or self.winner>=self.humans:
            raise ValueError('Сначала завершите текущее задание')
        return self.campaign_game(self.campaign['seed'],self.bot_levels,
                                  self.campaign['chapter']+1,aid,self.humans)

    def retry_campaign(self):
        if self.campaign is None:
            raise ValueError('Кампания не начата')
        return self.campaign_game(self.campaign['seed'],self.bot_levels,
                                  self.campaign['chapter'],self.campaign['aid'],self.humans)

    def generate_terrain(self):
        width,height=self.width,self.height
        shape=set()
        left=right=0
        for y in range(height):
            left=max(-1,min(2,left+self.rng.choice((-1,0,1))))
            right=max(-1,min(2,right+self.rng.choice((-1,0,1))))
            taper=round((abs(2*y/(height-1)-1)**2)*width*.24)
            for x in range(max(0,taper+left),min(width,width-taper-right)):
                shape.add((x,y))
        terrain={}
        for pos in sorted(shape):
            roll=self.rng.random()
            x,y=pos
            edge=y in (0,height-1) or x in (0,width-1) or any(cell not in shape for cell in adjacent(pos,width,height))
            terrain[pos]='water' if edge or roll<.07 else 'forest' if roll<.31 else 'hill' if roll<.45 else 'mountain' if roll<.49 else 'grass'
        return terrain

    def place_pass(self):
        passes=(6,11)
        for x,y in self.tiles:
            if x in (12,13):
                self.tiles[x,y]='grass' if y in passes else 'mountain'
            elif 3<=x<=21 and any(abs(y-crossing)<=2 for crossing in passes):
                self.tiles[x,y]='forest' if self.rng.random()<.25 else 'grass'
        for lane,y in enumerate(passes):
            player=lane%self.humans
            fort=self.city(player,(10,y),('Северная крепость','Южная крепость')[lane])
            fort.update(capital=lane<self.humans,pop=2,buildings=['walls'])
            fort['hp']=self.max_hp(fort)
            self.objectives.append(fort['id'])
            self.spawn(player,'warrior',(10,y))
            self.spawn(player,'archer',(9,y))
            self.spawn(player,'scout',(8,y))
            enemy=self.humans+lane
            camp=self.city(enemy,(19,y),('Северный лагерь','Южный лагерь')[lane])
            camp['capital']=True
            self.spawn(enemy,'warrior',(15,y))
            self.spawn(enemy,'warrior',(16,y))
            self.spawn(enemy,'catapult',(17,y))
            self.spawn(enemy,'archer',(18,y))
        for player in range(self.humans,self.humans+2):
            self._remember(player,vision_area(12,8,6,self.width,self.height))
        self.record_event('Сценарий','Удержите Северную и Южную крепости до окончания 20-го раунда.',
                          None,range(self.humans))

    def place_capital_scenario(self):
        for pos in self.tiles:
            x,y=pos
            if 3<=x<=22 and 5<=y<=12:
                self.tiles[pos]='forest' if self.rng.randrange(5)==0 else 'grass'
        for lane,y in enumerate((6,11)):
            player=lane%self.humans
            camp=self.city(player,(5,y))
            camp['capital']=lane<self.humans
            self.spawn(player,'warrior',(8,y))
            self.spawn(player,'catapult',(7,y))
            self.spawn(player,'archer',(6,y))
            enemy=self.humans+lane
            garrison=self.city(enemy,(21,y),('Восточный гарнизон','Южный гарнизон')[lane])
            garrison['capital']=True
            self.spawn(enemy,'warrior',(19,y))
            self.spawn(enemy,'archer',(20,y))
        capital=self.city(self.humans,(13,8),'Столица Рубежа')
        capital.update(capital=True,pop=2,buildings=['walls'])
        capital['hp']=self.max_hp(capital)
        self.objectives.append(capital['id'])
        self.spawn(self.humans,'warrior',capital['pos'])
        for player in range(len(self.players)):
            self._remember(player,vision_area(13,8,4,self.width,self.height))
        self.record_event('Сценарий','Захватите столицу и удержите её три полных раунда.',capital['pos'],range(self.humans))

    def place_mission(self,scenario):
        for x,y in self.tiles:
            if 3<=x<=22 and 4<=y<=13:
                self.tiles[x,y]='forest' if y not in (6,8,11) and self.rng.randrange(3)==0 else 'grass'
        for lane,y in enumerate((6,11)):
            player=lane%self.humans
            camp=self.city(player,(5,y),('Северный лагерь Союза','Южный лагерь Союза')[lane])
            camp['capital']=lane<self.humans
            self.spawn(player,'warrior',(7,y))
            if scenario=='recon':
                self.spawn(player,'scout',(8,y))
                self.mission_points.append({'pos':[12,y],'name':('Северный дозор','Южный дозор')[lane],'done':False})
            else:
                self.spawn(player,'archer',(8,y))
            if scenario=='convoy':
                caravan=self.spawn(player,'settler',(6,y))
                self.mission_units.append(caravan['id'])
            enemy=self.humans+lane
            rival=self.city(enemy,(20,y),('Северный лагерь Рубежа','Южный лагерь Рубежа')[lane])
            rival['capital']=True
            self.spawn(enemy,'warrior',(16,y))
            if scenario=='depot':
                depot=self.city(enemy,(13,y),('Северный склад','Южный склад')[lane])
                depot['hp']=30
                self.objectives.append(depot['id'])
                self.spawn(player,'catapult',(9,y))
        if scenario=='convoy':
            self.mission_points.append({'pos':[14,8],'name':'Склад союзников','done':False})
        known_goals=[tile['pos'] for tile in self.mission_points]+[city['pos'] for city in self.objective_cities()]
        for player in range(self.humans):
            self._remember(player,(tuple(pos) for pos in known_goals))
        self.record_event('Сценарий',CAMPAIGN_MISSIONS[scenario][1],None,range(self.humans))

    def visit_mission_point(self,unit):
        if unit['p']>=self.humans:
            return
        for point in self.mission_points:
            if point['done'] or point['pos']!=unit['pos']:
                continue
            if ((self.scenario=='recon' and unit['kind']!='settler')
                    or (self.scenario=='convoy' and unit['id'] in self.mission_units)):
                point['done']=True
                self.record_event('Кампания',point['name']+' · цель выполнена',unit['pos'],range(self.humans))
                self.check_win()
                break

    def remaining_capital_hold(self):
        if self.capital_capture is None:
            return CAPITAL_HOLD
        return max(0,CAPITAL_HOLD-max(0,self.turn-self.capital_capture-1))

    def capital_reinforcements(self):
        return sorted((city for city in self.cities if city['p']>=self.humans
                       and city['id'] not in self.objectives and city.get('capital')),key=lambda city:city['id'])

    def capital_round_start(self):
        forts=self.objective_cities()
        if forts and forts[0]['p']<self.humans and not self.remaining_capital_hold():
            self.winner=next(p for p in range(self.humans) if self.players[p]['alive'])
            self.victory_reason='capital_held'
            return
        if self.turn>self.max_turns:
            self.winner=self.humans
            self.turn=self.max_turns
            self.victory_reason='capital_timeout'
            return
        if self.turn in CAPITAL_WAVES:
            for city in self.capital_reinforcements():
                count=0
                for kind in ('warrior','archer'):
                    spot=self.deployment_tile(city)
                    if spot is not None:
                        self.spawn(city['p'],kind,spot)
                        count+=1
                if count:
                    self.record_event('Сценарий',f'{city["name"]}: прибыло отрядов — {count}.',city['pos'],range(2))

    def objective_cities(self):
        return [city for city in self.cities if city['id'] in self.objectives]

    def team_markers(self,player):
        return self.markers if self.humans==2 and player in (0,1) else []

    def set_marker(self,pos,kind):
        pos=tuple(pos)
        if (self.winner is not None or self.active>=self.humans or self.humans!=2
                or pos not in self._seen[self.active] or kind not in (*TACTICAL_MARKERS,None)):
            return False
        self.markers=[marker for marker in self.markers if tuple(marker['pos'])!=pos]
        if kind is not None:
            self.markers.append({'pos':list(pos),'kind':kind,'player':self.active})
        return True

    def place_factions(self):
        width,height=self.width,self.height
        center=(width//2,height//2)
        west,east=round(width*.24),round(width*.73)
        north,south=round(height*.25),round(height*.71)
        if self.rng.randrange(2):
            anchors=[(west,north),(east,north),(west,south),(east,south)]
        else:
            anchors=[(west,north),(west,south),(east,north),(east,south)]
        if self.rng.randrange(2):
            anchors=anchors[2:]+anchors[:2]
        if self.humans==1:
            self.rng.shuffle(anchors)
        starts=[]
        for anchor in anchors[:len(self.players)]:
            candidates=[pos for pos in self.tiles if distance(pos,anchor)<=2
                        and pos[0] not in (0,width-1) and pos[1] not in (0,height-1)
                        and len(self.neighbors(pos))==6
                        and all(distance(pos,other)>=6 for other in starts)]
            starts.append(self.rng.choice(candidates or [anchor]))

        self.tiles[center]='grass'
        for player,pos in enumerate(starts):
            ring=vision_area(*pos,2,width,height).intersection(self.tiles)
            for cell in ring:
                if cell[0] not in (0,width-1) and cell[1] not in (0,height-1):
                    self.tiles[cell]='grass' if self.rng.random()<.72 else 'forest'
            self.tiles[pos]='grass'
            scout=min(self.neighbors(pos),key=lambda cell:distance(cell,center))
            self.tiles[scout]='grass'
            self.city(player,pos,['Солнечный венец','Тихая гавань','Алая крепость','Лунный престол'][player])['capital']=True
            self.spawn(player,'warrior',pos)
            self.spawn(player,'scout',scout)

        # Bridge a gap only when a capital has no existing land route to the interior.
        connected=self.land_from(center)
        for start in starts:
            if start in connected:
                continue
            step=start
            while step not in connected:
                self.tiles[step]='grass'
                step=min(self.neighbors(step),key=lambda cell:distance(cell,center))
            connected=self.land_from(center)

        for player,start in enumerate(starts):
            candidates=sorted(pos for pos in connected if 5<=distance(pos,start)<=7
                              and distance(pos,center)<distance(start,center)
                              and all(distance(pos,city['pos'])>=3 for city in self.cities))
            if candidates:
                pos=self.rng.choice(candidates)
                names=('Янтарный дозор','Ивовый дозор','Медный дозор','Сумеречный дозор')
                self.city(-1,pos,names[player])['hp']=28
                self.record_event('Начало партии','В глубине материка есть нейтральные города.',None,[player])

        for name in ('Старый брод','Вольный берег','Перекрёсток'):
            candidates=[pos for pos in connected if all(distance(pos,city['pos'])>=4 for city in self.cities)
                        and not self.unit_at(pos)]
            if candidates:
                pos=min(candidates,key=lambda cell:(distance(cell,center),cell))
                self.city(-1,pos,name)

    def place_control_points(self):
        center=(self.width//2,self.height//2)
        occupied={tuple(city['pos']) for city in self.cities}|{tuple(pos) for pos in self.sites}
        for capital in (city for city in self.cities if city.get('capital')):
            start=tuple(capital['pos'])
            reachable={start}
            edge={start}
            for _ in range(5):
                edge={cell for pos in edge for cell in self.neighbors(pos)
                      if cell not in reachable and TERRAIN[self.tiles[cell]][2]<99}
                reachable.update(edge)
            for kind in CONTROL_POINTS:
                choices=[pos for pos in reachable if 3<=distance(start,pos)<=5
                         and pos not in occupied and not self.unit_at(pos)
                         and all(distance(pos,point['pos'])>=3 for point in self.control_points)]
                if choices:
                    pos=min(choices,key=lambda pos:(distance(pos,center),distance(pos,start),pos))
                    self.control_points.append({'pos':list(pos),'kind':kind})
                    occupied.add(pos)

    def control_point(self,pos):
        pos=tuple(pos)
        return next((point for point in self.control_points if tuple(point['pos'])==pos),None)

    def crossing_income(self,player):
        positions={tuple(point['pos']) for point in self.control_points if point['kind']=='crossing'}
        return CROSSING_GOLD*sum(unit['p']==player and unit['kind']!='settler'
                                 and tuple(unit['pos']) in positions for unit in self.units)

    def land_from(self,start):
        visited={start}
        pending=deque([start])
        while pending:
            for cell in self.neighbors(pending.popleft()):
                if cell not in visited and TERRAIN[self.tiles[cell]][2]<99:
                    visited.add(cell)
                    pending.append(cell)
        return visited

    def neighbors(self,pos):
        return tuple(cell for cell in adjacent(tuple(pos),self.width,self.height) if cell in self.tiles)

    def level(self,player):
        return self.bot_levels[player-self.humans] if player>=self.humans else self.difficulty

    def uid(self):
        n=self.next_id; self.next_id+=1; return n

    def allied(self,a,b):
        return a==b or (self.humans==2 and a in (0,1) and b in (0,1)) or (
            self.bot_allies and a>=self.humans and b>=self.humans)

    def message(self,text): self.log=(self.log+[text])[-80:]

    def record_event(self,kind,text,pos,viewers):
        audience=[p for p in range(self.humans) if p in viewers]
        if not audience:
            return
        self.events.append({'id':self.next_event_id,'turn':self.turn,'kind':kind,'text':text,
                            'pos':list(pos) if pos is not None else None,'viewers':audience})
        self.next_event_id+=1
        del self.events[:-160]

    def events_for(self,player):
        return [event for event in reversed(self.events) if player in event['viewers']]

    def combat_viewers(self,pos,*owners):
        return [p for p in range(self.humans) if p in owners or pos in self.visible(p)]

    def spawn(self,p,kind,pos):
        u={'id':self.uid(),'p':p,'kind':kind,'pos':list(pos),'hp':TROOPS[kind][1],'mp':TROOPS[kind][3],'acted':False}
        self.units.append(u)
        self.reveal(u)
        return u

    def city(self,p,pos,name=None):
        c={'id':self.uid(),'p':p,'pos':list(pos),'name':name or self.city_name(),'pop':1,'food':0,'hp':90,'buildings':[],'queue':'warrior','progress':0}
        self.cities.append(c)
        self.reveal(c)
        return c

    def city_name(self):
        used={c['name'].casefold() for c in self.cities}
        roots=('Липовый','Янтарный','Серебряный','Тихий','Кедровый','Северный','Белый','Соколиный','Лунный','Медный')
        names=[a+' '+b for a in roots for b in ('брод','бор','ключ','мыс','берег','вал','холм','дол','утёс','кряж')]
        prefix=''
        while True:
            choices=[prefix+n for n in names if (prefix+n).casefold() not in used]
            if choices: return self.rng.choice(choices)
            prefix+='Новый '

    def rename(self,city,name):
        name=' '.join(name.split())
        if self.winner is not None or city not in self.owned(self.active) or not 1<=len(name)<=32: return False
        if any(c is not city and c['name'].casefold()==name.casefold() for c in self.cities): return False
        city['name']=name
        return True

    def raze_reward(self,city):
        return 12+4*city['pop']+4*len(city['buildings'])

    def raze(self,city):
        if self.winner is not None or city not in self.owned(self.active) or city.get('capital') or city['id'] in self.objectives: return False
        reward=self.raze_reward(city)
        self.cities.remove(city)
        player=self.players[self.active]
        player['gold']+=reward
        self.add_economy_entry(self.active,'Разграблен город '+city['name'],income=reward,balance=player['gold'])
        self.record_event('Город','Разграблен город '+city['name'],city['pos'],[self.active])
        self.check_elimination(self.active)
        self.check_win()
        self.update_vision()
        return True

    def unit_at(self,pos): return next((u for u in self.units if tuple(u['pos'])==tuple(pos)),None)
    def city_at(self,pos): return next((c for c in self.cities if tuple(c['pos'])==tuple(pos)),None)
    def owned(self,p): return [c for c in self.cities if c['p']==p]
    def tech(self,p,t): return p>=0 and t in self.players[p]['tech']
    def max_hp(self,c): return 80+c['pop']*10+(60 if 'walls' in c['buildings'] else 0)

    def yield_sources(self,city):
        player=city['p']
        terrain=[self.tiles[pos] for pos in self.neighbors(city['pos'])]
        people=city['pop']
        buildings=city['buildings']
        mine=min(3,terrain.count('mountain')) if 'mine' in buildings else 0
        return {
            'Еда': (('База',2),('Равнины',terrain.count('grass')),
                    ('Земледелие',2*self.tech(player,'farms')),('Амбар',3*('farm' in buildings)),
                    ('Пристань',min(3,terrain.count('water'))*('pier' in buildings)),
                    ('Орошение',self.tech(player,'irrigation')),('Севооборот',2*('farm' in buildings)*self.tech(player,'rotation'))),
            'Производство': (('База',CITY_BASE_PRODUCTION),('Холмы',2*terrain.count('hill')),('Леса',terrain.count('forest')),('Жители',people-1),('Каменоломни',2*('hill' in terrain)*self.tech(player,'quarry')),
                             ('Каменное дело',2*self.tech(player,'masonry')),('Мастерская',3*('forge' in buildings)),('Гильдии',self.tech(player,'guilds')),
                             ('Механика',2*('forge' in buildings)*self.tech(player,'mechanics')),('Горный рудник',mine)),
            'Золото': (('База',CITY_BASE_GOLD),('Население',2*people),('Торговля',4*self.tech(player,'trade')),('Рынок',4*('market' in buildings)),('Пристань',2*('pier' in buildings)),('Хартии',3*self.tech(player,'charter')),('Банки',3*('market' in buildings)*self.tech(player,'banking')),('Горный рудник',int(mine>0)),('Прикладная наука',self.players[player].get('level',0) if player>=0 else 0)),
            'Наука': (('База',2),('Население',people),('Письменность',2*self.tech(player,'writing')),
                      ('Библиотека',3*('library' in buildings)),('Академии',3*self.tech(player,'academy')),('Картография',self.tech(player,'cartography')),
                      ('Книгопечатание',2*('library' in buildings)*self.tech(player,'printing'))),
        }

    def yields(self,city):
        return tuple(sum(amount for _,amount in parts) for parts in self.yield_sources(city).values())

    def growth_cost(self,city):
        return 12+city['pop']*7

    def food_forecast(self,city,harvest):
        population=city['pop']
        balance=harvest-population
        stock=city['food']
        threshold=self.growth_cost(city)
        at_capacity=population>=10
        available=max(0,stock+balance)
        if at_capacity:
            available=min(stock,available)
        grows=not at_capacity and available>=threshold and balance>=0
        spent=threshold if grows else 0
        turns=None
        if grows:
            turns=1
        elif not at_capacity and balance>0:
            turns=(threshold-stock+balance-1)//balance
        return {'stock':stock,'harvest':harvest,'consumption':population,'balance':balance,
                'threshold':threshold,'spent':spent,'after':available-spent,
                'grows':grows,'turns':turns,'at_capacity':at_capacity}

    def army_budget(self,treasury,unit_count):
        return {'due':unit_count,'expense':min(treasury,unit_count),
                'balance':max(0,treasury-unit_count),'shortfall':max(0,unit_count-treasury)}

    def rush_price(self,city):
        return max(0,self.cost(city['queue'])-city['progress'])*2

    def add_economy_entry(self,player,description,*,income=0,expense=0,balance,resources=None):
        if player>=self.humans:
            return
        entries=self.economy_log[player]
        entries.append({'turn':self.turn,'description':description,'income':income,
                        'expense':expense,'balance':balance,'resources':resources})
        del entries[:-100]

    def ally_gold_forecast(self,amount):
        player=self.active
        if (self.humans!=2 or player not in (0,1) or self.winner is not None
                or not all(self.players[p]['alive'] for p in (0,1))
                or type(amount) is not int or not 1<=amount<=self.players[player]['gold']):
            return None
        forecast=self.economy_forecast(player)
        return self.army_budget(forecast['treasury']-amount+forecast['income'],forecast['due'])

    def send_ally_gold(self,amount):
        if self.ally_gold_forecast(amount) is None:
            return False
        sender=self.active
        ally=1-sender
        self.players[sender]['gold']-=amount
        self.players[ally]['gold']+=amount
        self.add_economy_entry(sender,'Помощь союзнику',expense=amount,balance=self.players[sender]['gold'])
        self.add_economy_entry(ally,'Помощь от союзника',income=amount,balance=self.players[ally]['gold'])
        self.record_event('Команда',f'Игрок {sender+1} передал игроку {ally+1} золото: {amount}.',None,(sender,ally))
        return True

    def economy_forecast(self,player):
        cities=[]
        food_by_city={}
        reserved=set()
        units=sum(unit['p']==player for unit in self.units)
        for city in self.owned(player):
            food,production,gold,science=self.yields(city)
            food_plan=self.food_forecast(city,food)
            food_by_city[city['id']]=food_plan
            cities.append((city,food,food_plan['balance'],production,gold,science))
            order=city['queue']
            if player>=self.humans and order in TROOPS and city['progress']+production>=self.cost(order):
                destination=self.deployment_tile(city,reserved)
                if destination is not None:
                    reserved.add(destination)
        crossings=self.crossing_income(player)
        income=sum(row[4] for row in cities)+crossings
        treasury=self.players[player]['gold']
        return {'cities':cities,'food_by_city':food_by_city,'units':units,'new_units':len(reserved),'income':income,'crossings':crossings,
                'treasury':treasury,**self.army_budget(treasury+income,units+len(reserved))}

    def settle_upkeep(self,player):
        army=[unit for unit in self.units if unit['p']==player]
        treasury=self.players[player]['gold']
        budget=self.army_budget(treasury,len(army))
        self.players[player]['gold']=budget['balance']
        if budget['shortfall']:
            released=sorted(army,key=lambda unit:(unit['kind']=='settler',-unit['id']))[:budget['shortfall']]
            ids={unit['id'] for unit in released}
            self.units=[unit for unit in self.units if unit['id'] not in ids]
            names=', '.join(TROOPS[unit['kind']][0] for unit in released[:3])
            if len(released)>3:
                names+=f' и ещё {len(released)-3}'
            text=f'Не хватило золота. Распущено отрядов: {len(released)} ({names}).'
            self.message(text)
            self.record_event('Казна',text,released[0]['pos'],[player])
        return budget

    def reachable(self,u):
        return self.movement_options(u)[0]

    def movement_options(self,u):
        start=tuple(u['pos'])
        costs={start:0}; parents={}; queue=deque([start])
        occupied={tuple(unit['pos']) for unit in self.units if unit is not u}
        hostile={tuple(c['pos']) for c in self.cities if not self.allied(c['p'],u['p'])}
        forest_cost=1 if self.tech(u['p'],'roads') else 2
        while queue:
            loc=queue.popleft()
            for n in self.neighbors(loc):
                if n in occupied or n in hostile: continue
                terrain=self.tiles[n]
                cost=costs[loc]+(forest_cost if terrain=='forest' else TERRAIN[terrain][2])
                if cost<=u['mp'] and cost<costs.get(n,999):
                    costs[n]=cost
                    parents[n]=loc
                    queue.append(n)
        return costs,parents

    def travel_plan(self,unit,destination):
        """Return (cell, turn offset) steps through explored land."""
        player=unit['p']
        start=tuple(unit['pos'])
        destination=tuple(destination)
        maximum=TROOPS[unit['kind']][3]
        known=self._seen[player]
        visible=self.visible(player)
        occupied={tuple(other['pos']) for other in self.units
                  if other is not unit and tuple(other['pos']) in visible}
        occupied.update(tuple(city['pos']) for city in self.cities
                        if not self.allied(city['p'],player) and tuple(city['pos']) in known)
        if destination==start or destination not in known or destination in occupied:
            return []
        forest_cost=1 if self.tech(player,'roads') else 2
        ranks={start:(0,-unit['mp'])}
        queue=[(0,-unit['mp'],start)]
        parents={}
        while queue:
            turn,negative_left,pos=heappop(queue)
            if ranks[pos]!=(turn,negative_left):
                continue
            if pos==destination:
                plan=[]
                while pos!=start:
                    plan.append((pos,ranks[pos][0]))
                    pos=parents[pos]
                return plan[::-1]
            for cell in self.neighbors(pos):
                if cell not in known or cell in occupied:
                    continue
                terrain=self.tiles[cell]
                cost=forest_cost if terrain=='forest' else TERRAIN[terrain][2]
                if cost>maximum:
                    continue
                rank=(turn,negative_left+cost) if cost<=-negative_left else (turn+1,cost-maximum)
                if rank<ranks.get(cell,(float('inf'),0)):
                    ranks[cell]=rank
                    parents[cell]=pos
                    heappush(queue,(*rank,cell))
        return []

    def order_travel(self,unit,destination):
        if self.winner is not None or unit['p']!=self.active or unit not in self.units:
            return False
        if not self.travel_plan(unit,destination):
            return False
        self.cancel_travel(unit)
        unit['destination']=list(destination)
        self.advance_travel(unit)
        return True

    def cancel_travel(self,unit):
        unit.pop('destination',None)
        unit.pop('route_notice',None)

    def advance_travel(self,unit):
        destination=unit.get('destination')
        if destination is None:
            return
        plan=self.travel_plan(unit,destination)
        reason=None
        if not plan:
            reason='Путь перекрыт.'
        for pos,turn in plan:
            current=tuple(unit['pos'])
            if any(not self.allied(other['p'],unit['p']) and distance(current,other['pos'])<=2
                   for other in self.units):
                reason='Рядом вражеский отряд.'
                break
            if turn>0:
                return
            if not self.act(unit['id'],pos):
                reason='Путь перекрыт.'
                break
            if self.winner is not None:
                return
            # A manual action clears the route; retain the destination while following it.
            unit['destination']=destination
        self.cancel_travel(unit)
        if reason:
            unit['route_notice']=reason
            self.record_event('Маршрут',f"{TROOPS[unit['kind']][0]} остановился. {reason}",unit['pos'],[unit['p']])

    def strength(self,u):
        base=TROOPS[u['kind']][2]
        return base+2*self.tech(u['p'],'steel')+self.tech(u['p'],'drill') if base else 0

    def set_waiting(self,uid,waiting):
        unit=next((u for u in self.units if u['id']==uid and u['p']==self.active),None)
        if not unit or not unit['mp'] or self.winner is not None:
            return False
        unit['waiting']=waiting
        return True

    def healing_sources(self,unit,include_next_research=False):
        if unit['acted']:
            return []
        player=unit['p']
        city=self.city_at(unit['pos'])
        pending=self.players[player]['research'] if include_next_research else None
        if pending in ('medicine','logistics'):
            research=self.players[player]
            rate=sum(self.yields(owned_city)[3] for owned_city in self.owned(player))
            if research['science']+rate<TECHS[pending][1]:
                pending=None
        sources=[('Отдых',4)]
        if city and self.allied(city['p'],player):
            sources.append(('Город',4))
        if self.tech(player,'medicine') or pending=='medicine':
            sources.append(('Медицина',4))
        if self.tech(player,'logistics') or pending=='logistics':
            sources.append(('Снабжение',2))
        return sources

    def healing(self,unit):
        missing=TROOPS[unit['kind']][1]-unit['hp']
        return min(missing,sum(amount for _,amount in self.healing_sources(unit)))

    def preview(self,u,pos):
        reach=distance(u['pos'],pos)
        if u['acted'] or u['mp']<=0 or not 1<=reach<=TROOPS[u['kind']][4]:
            return None
        power=self.strength(u)
        if not power:
            return None
        target=self.unit_at(pos)
        c=self.city_at(pos)
        if target and not self.allied(u['p'],target['p']):
            defense={'forest':4,'hill':2}.get(self.tiles[tuple(pos)],0)+(2 if c else 0)
            damage=max(2,power+4-defense)
            ret=max(2,self.strength(target)-4) if self.strength(target) and reach==1 else 0
            return target,damage,ret
        if c and not self.allied(u['p'],c['p']):
            if target: return None
            damage=power*(2 if u['kind']=='catapult' else 1)
            return c,damage,4 if c['p']>=0 and reach==1 else 0
        return None

    def combat_result(self,unit,pos):
        hit=self.preview(unit,pos)
        if hit is None:
            return None
        target,damage,reply=hit
        remaining=max(0,target['hp']-damage)
        capture=False
        if 'kind' not in target and not remaining:
            capture=unit['kind'] in CITY_CAPTURERS and unit['hp']>reply
            remaining=self.max_hp(target)//2 if capture else 1
        return target,damage,reply,remaining,max(0,unit['hp']-reply),capture

    def act(self,uid,pos):
        u=next((u for u in self.units if u['id']==uid and u['p']==self.active),None)
        if not u or self.winner is not None: return False
        pos=tuple(pos)
        if pos not in self.visible(u['p']): return False
        hit=self.combat_result(u,pos)
        if hit:
            self.cancel_travel(u)
            target,damage,ret,remaining,attacker_hp,capture=hit
            old_target_hp=target['hp']
            viewers=self.combat_viewers(pos,u['p'],target['p'])
            attacker=TROOPS[u['kind']][0]
            old_attacker_hp=u['hp']; u['hp']=attacker_hp; u['mp']=0; u['acted']=True; u.pop('waiting',None)
            target['hp']=remaining
            self.message(f"{TROOPS[u['kind']][0]}: нанесено {damage} урона.")
            target_name=TROOPS[target['kind']][0] if 'kind' in target else target['name']
            if capture:
                text=f'Захвачен город {target_name} · {NATIONS[u["p"]][0]}'
            elif 'kind' in target and not remaining:
                text=f'{attacker} уничтожает отряд «{target_name}»'
            else:
                label='отряд' if 'kind' in target else 'город'
                text=f'{attacker} атакует {label} «{target_name}»'
            text+=f' · цель {old_target_hp} → {remaining} ОЗ · {attacker} {old_attacker_hp} → {attacker_hp} ОЗ'
            self.record_event('Бой',text,pos,viewers)
            if 'kind' in target:
                if target['hp']<=0: self.units.remove(target)
            elif capture:
                old=target['p']; target['p']=u['p']; target['queue']='warrior'; target['progress']=0
                if self.scenario=='capital' and target['id'] in self.objectives:
                    self.capital_capture=self.turn if u['p']<self.humans else None
                for field in ('paused_production','orders','reserve'):
                    target.pop(field,None)
                u['pos']=list(pos); self.message(f"Захвачен город {target['name']}!")
                self.reveal(target)
                self.reveal(u)
                self.check_elimination(old)
            elif old_target_hp<=damage:
                self.message('Для захвата нужен воин, конница или гвардеец рядом с городом.')
            if u['hp']<=0: self.units.remove(u)
            self.check_win(); return True
        reachable=self.reachable(u)
        if pos in reachable and pos!=tuple(u['pos']):
            self.cancel_travel(u)
            u['mp']-=reachable[pos]; u['pos']=list(pos); u.pop('waiting',None)
            if list(pos) in self.sites:
                self.sites.remove(list(pos))
                self.players[u['p']]['gold']+=20
                self.add_economy_entry(u['p'],'Находка в руинах',income=20,balance=self.players[u['p']]['gold'])
                self.record_event('Разведка','Обследованы руины: +20 золота',pos,[u['p']])
            self.reveal(u)
            self.visit_mission_point(u)
            return True
        return False

    def settlement_problem(self,pos):
        if self.tiles.get(tuple(pos)) in (None,'water','mountain'):
            return 'Для города нужна проходимая суша.'
        if self.control_point(pos) or any(tuple(point['pos'])==tuple(pos) for point in self.mission_points):
            return 'Здесь расположена контрольная точка.'
        if any(distance(pos,c['pos'])<3 for c in self.cities):
            return 'До ближайшего города должно быть не менее 3 клеток.'
        return None

    def settlement_forecast(self,player,pos):
        city={'p':player,'pos':pos,'pop':1,'food':0,'buildings':[]}
        food,production,gold,science=self.yields(city)
        return self.food_forecast(city,food),production,gold,science

    def found(self,uid):
        u=next((u for u in self.units if u['id']==uid and u['p']==self.active and u['kind']=='settler'),None)
        if self.winner is not None or not u or uid in self.mission_units or self.settlement_problem(u['pos']): return False
        city=self.city(u['p'],u['pos']); self.units.remove(u); self.message('Основан новый город.')
        self.record_event('Город',f"Основан город {city['name']}",city['pos'],[city['p']])
        return True

    def available(self,p): return [k for k,v in TROOPS.items() if v[6] is None or self.tech(p,v[6])]
    def cost(self,k): return TROOPS[k][5] if k in TROOPS else BUILDINGS[k][1]

    def building_options(self,city):
        terrain={self.tiles[pos] for pos in self.neighbors(city['pos'])}
        requirements={'pier':'water','mine':'mountain'}
        return [key for key in BUILDINGS if key not in city['buildings']
                and (key not in requirements or requirements[key] in terrain)]

    def enqueue_order(self,city,key):
        if self.winner is not None or city not in self.owned(self.active):
            return False
        orders=city.setdefault('orders',[])
        if (key not in self.available(self.active) and key not in self.building_options(city)
                or key in BUILDINGS and (key==city['queue'] or key in orders)):
            return False
        if not city['queue']:
            return self.set_queue(city['id'],key)
        orders.append(key)
        return True

    def prioritize_order(self,city,key,index=None):
        if key is None or self.winner is not None or city not in self.owned(self.active) or key==city['queue']:
            return False
        orders=city.setdefault('orders',[])
        if index is not None and (not 0<=index<len(orders) or orders[index]!=key):
            return False
        previous=city['queue']
        if not self.set_queue(city['id'],key):
            return False
        if key in TROOPS:
            if index is not None:
                orders.pop(index)
            elif key in orders:
                orders.remove(key)
        if previous is not None:
            orders.insert(0,previous)
        return True

    def edit_orders(self,city,index,step=None):
        orders=city.get('orders',[])
        if self.winner is not None or city not in self.owned(self.active) or not 0<=index<len(orders):
            return False
        if step is None:
            orders.pop(index)
        elif 0<=index+step<len(orders):
            orders[index],orders[index+step]=orders[index+step],orders[index]
        return True

    def deploy_reserve(self,city,index,pos):
        reserve=city.get('reserve',[])
        if (self.winner is not None or city not in self.owned(self.active)
                or not 0<=index<len(reserve) or tuple(pos) not in self.deployment_options(city)):
            return False
        self.spawn(city['p'],reserve.pop(index),tuple(pos))
        return True

    def set_queue(self,cid,kind):
        c=next((c for c in self.cities if c['id']==cid and c['p']==self.active),None)
        if self.winner is not None or not c:
            return False
        if kind is not None and kind not in self.available(self.active) and kind not in self.building_options(c):
            return False
        if c['queue'] != kind:
            if kind in BUILDINGS and kind in c.get('orders',[]):
                c['orders'].remove(kind)
            paused = c.setdefault('paused_production', {})
            if c['queue'] and c['progress']:
                paused[c['queue']] = c['progress']
            c['queue'] = kind
            c['progress'] = paused.pop(kind, 0) if kind is not None else 0
        return True

    def forecast_production(self,city,production):
        keys=([city['queue']]+city.get('orders',[])) if city['queue'] else []
        paused=dict(city.get('paused_production',{}))
        remaining=production
        for index,key in enumerate(keys):
            progress=city['progress'] if index==0 else paused.pop(key,0)
            remaining-=min(remaining,max(0,self.cost(key)-progress))
            if remaining==0:
                break
        return production-remaining

    def production_schedule(self,city):
        if not city['queue']:
            return []
        rate=self.yields(city)[1]
        paused=dict(city.get('paused_production',{}))
        work_left=0
        schedule=[]
        for i,key in enumerate([city['queue'],*city.get('orders',[])]):
            progress=city['progress'] if i==0 else paused.pop(key,0)
            work_left+=max(0,self.cost(key)-progress)
            turn=max(1,(work_left+rate-1)//rate) if rate else None
            schedule.append((key,progress,turn))
        return schedule

    def production_progress(self, city, kind):
        if city['queue'] == kind:
            return city['progress']
        return city.get('paused_production', {}).get(kind, 0)

    def rush(self,cid,pos=None):
        c=next((c for c in self.cities if c['id']==cid and c['p']==self.active),None)
        if self.winner is not None or not c or not c['queue']: return False
        if c['queue'] in TROOPS:
            if pos is None and self.active>=self.humans: pos=self.deployment_tile(c)
            if (pos is not None or self.active>=self.humans) and pos not in self.deployment_options(c): return False
        cost=self.rush_price(c)
        if self.players[self.active]['gold']<cost: return False
        order=c['queue']
        self.players[self.active]['gold']-=cost
        c['progress']=self.cost(order)
        self.finish_build(c,pos)
        if cost:
            item=TROOPS[order][0] if order in TROOPS else BUILDINGS[order][0]
            self.add_economy_entry(self.active,f"{c['name']} · покупка: {item}",
                                   expense=cost,balance=self.players[self.active]['gold'])
        return True

    def deployment_options(self,city,reserved=()):
        options=[]
        for pos in (tuple(city['pos']),*self.neighbors(city['pos'])):
            if pos in reserved or self.unit_at(pos) or TERRAIN[self.tiles[pos]][2]>=99:
                continue
            occupant=self.city_at(pos)
            if occupant is None or self.allied(occupant['p'],city['p']):
                options.append(pos)
        return options

    def deployment_tile(self,city,reserved=()):
        return next(iter(self.deployment_options(city,reserved)),None)

    def finish_build(self,c,pos=None):
        key=c['queue']
        if not key or c['progress']<self.cost(key):
            return False
        human=c['p']<self.humans
        if key in TROOPS:
            if human and pos is None:
                c.setdefault('reserve',[]).append(key)
            else:
                spot=pos if pos is not None else self.deployment_tile(c)
                if spot is None:
                    return False
                self.spawn(c['p'],key,spot)
        else:
            c['buildings'].append(key)
            if key=='walls':
                c['hp']+=60
        c['progress']=0
        if human or key in BUILDINGS:
            orders=c.get('orders',[])
            c['queue']=orders.pop(0) if orders else None
            if c['queue']:
                c['progress']=c.get('paused_production',{}).pop(c['queue'],0)
        title=TROOPS[key][0] if key in TROOPS else BUILDINGS[key][0]
        self.record_event('Производство',f"{c['name']}: готово — {title}.",c['pos'],[c['p']])
        return True

    def enqueue_research(self,p,key):
        if self.winner is not None or p!=self.active or key not in TECHS:
            return False
        player=self.players[p]
        queue=player.setdefault('research_queue',[])
        active=player['research']
        available=set(player['tech'])|set(queue)|{active}
        if key in available or not set(TECHS[key][2]).issubset(available):
            return False
        if active is None:
            return self.choose_research(p,key)
        queue.append(key)
        return True

    def prune_research_queue(self,p):
        player=self.players[p]
        available=set(player['tech'])|{player['research']}
        queue=[]
        for key in player.get('research_queue',[]):
            if key not in available and set(TECHS[key][2]).issubset(available):
                queue.append(key)
                available.add(key)
        player['research_queue']=queue

    def remove_research(self,p,index):
        if self.winner is not None or p!=self.active:
            return False
        queue=self.players[p].get('research_queue',[])
        if not 0<=index<len(queue):
            return False
        queue.pop(index)
        self.prune_research_queue(p)
        return True

    def move_research(self,p,index,step):
        if self.winner is not None or p!=self.active:
            return False
        player=self.players[p]
        queue=player.get('research_queue',[])
        target=index+step
        if step not in (-1,1) or not 0<=index<len(queue) or not 0<=target<len(queue):
            return False
        proposed=queue.copy()
        proposed[index],proposed[target]=proposed[target],proposed[index]
        available=set(player['tech'])|{player['research']}
        for key in proposed:
            if not set(TECHS[key][2])<=available:
                return False
            available.add(key)
        player['research_queue']=proposed
        return True

    def choose_research(self,p,key):
        if self.winner is not None or p!=self.active:
            return False
        if key not in TECHS or self.tech(p,key) or not all(self.tech(p,t) for t in TECHS[key][2]): return False
        player = self.players[p]
        current = player['research']
        if current != key:
            paused = player.setdefault('paused_research', {})
            if current and player['science']:
                paused[current] = player['science']
            player['research'] = key
            player['science'] = paused.pop(key, 0) if current else player['science']+paused.pop(key,0)
            queue=[other for other in player.get('research_queue',[]) if other!=key]
            if current:
                known=set(player['tech'])
                if set(TECHS[current][2])<=known:
                    queue.insert(0,current)
            player['research_queue']=queue
            self.prune_research_queue(p)
        return True

    def research_progress(self, p, key):
        player = self.players[p]
        if player['research'] == key:
            return player['science']
        return player.get('paused_research', {}).get(key, 0)

    def research_schedule(self,p,rate):
        player=self.players[p]
        if not player['research']:
            return []
        available=0
        turn=0
        schedule=[]
        for key in [player['research'],*player.get('research_queue',[])]:
            progress=self.research_progress(p,key)
            need=TECHS[key][1]-progress-available
            if turn is not None:
                if need>0 and not rate:
                    turn=None
                else:
                    elapsed=(need+rate-1)//rate if need>0 else 1
                    turn+=elapsed
                    available+=elapsed*rate+progress-TECHS[key][1]
            schedule.append((key,progress,turn))
        return schedule

    def end_turn(self):
        if self.winner is not None: return
        p=self.active; player=self.players[p]
        resources={'food':0,'food_used':0,'food_spent':0,'population_growth':0,'food_change':0,'production':0,'assigned':0,'science':0,'units':0,'due':0}
        income=0
        for c in self.owned(p):
            f,pr,g,s=self.yields(c); player['gold']+=g; player['science']+=s
            food=self.food_forecast(c,f)
            income+=g
            resources['food']+=f
            resources['food_used']+=food['consumption']
            resources['food_spent']+=food['spent']
            resources['population_growth']+=int(food['grows'])
            resources['food_change']+=food['after']-food['stock']
            resources['production']+=pr
            resources['science']+=s
            c['food']=food['after']
            if food['grows']:
                c['pop']+=1
                self.record_event('Город',f"{c['name']} · население выросло до {c['pop']}.",c['pos'],[p])
            c['hp']=min(self.max_hp(c),c['hp']+7)
            production_left=pr
            while c['queue']:
                applied=min(production_left,max(0,self.cost(c['queue'])-c['progress']))
                resources['assigned']+=applied
                c['progress']+=applied
                production_left-=applied
                if not self.finish_build(c) or p>=self.humans or not production_left:
                    break
        crossings=self.crossing_income(p)
        player['gold']+=crossings
        income+=crossings
        resources['crossings']=crossings
        budget=self.settle_upkeep(p)
        resources['units']=budget['due']
        resources['due']=budget['due']
        resources['shortfall']=budget['shortfall']
        self.add_economy_entry(p,'Итог хода: города и содержание',income=income,expense=budget['expense'],
                               balance=player['gold'],resources=resources)
        k=player['research']
        if k and player['science']>=TECHS[k][1]:
            player['science']-=TECHS[k][1]; player.setdefault('level',0)
            if k=='future': player['level']+=1
            else: player['tech'].append(k)
            self.message(f"{NATIONS[p][0]}: изучено «{TECHS[k][0]}».")
            city=next(iter(self.owned(p)),None)
            self.record_event('Наука',f"Изучено «{TECHS[k][0]}»",city['pos'] if city else None,[p])
            queue=player.get('research_queue',[])
            next_key=queue.pop(0) if queue else next(
                (t for t in TECHS if not self.tech(p,t) and all(self.tech(p,req) for req in TECHS[t][2])),None)
            player['research']=next_key
            if next_key:
                player['science']+=player.get('paused_research',{}).pop(next_key,0)
        for u in self.units:
            if u['p']==p:
                u['hp']+=self.healing(u)
                u['mp']=TROOPS[u['kind']][3]; u['acted']=False
                u.pop('waiting',None)
        last_round=self.turn
        for _ in self.players:
            self.active=(self.active+1)%len(self.players)
            if self.active==0: self.turn+=1
            if self.players[self.active]['alive']: break
        self.check_win()
        if self.winner is None and self.scenario=='capital' and self.turn!=last_round:
            self.capital_round_start()
        if self.turn>self.max_turns and self.winner is None and self.scenario=='pass':
            self.winner=0
            self.turn=self.max_turns
            self.victory_reason='pass_held'
        if self.turn>self.max_turns and self.winner is None and self.scenario:
            self.winner=self.humans
            self.turn=self.max_turns
            self.victory_reason='mission_timeout'
        if self.turn>self.max_turns and self.winner is None:
            scores=self.scores()
            self.victory_reason='score'
            self.winner=max((i for i,pl in enumerate(self.players) if pl['alive']),key=lambda i:scores[i]); self.turn=self.max_turns; self.message('Лимит ходов: победа по очкам развития.')

        if self.winner is None and self.active<self.humans:
            for unit in self.units:
                if self.winner is not None:
                    break
                if unit['p']==self.active and unit.get('destination') is not None:
                    self.advance_travel(unit)

    def scores(self):
        scores=[sum(c['pop']*5+10 for c in self.owned(p))+len(player['tech'])*8
                for p,player in enumerate(self.players)]
        if self.humans==2:
            scores[0]=scores[1]=scores[0]+scores[1]
        if self.bot_allies:
            combined=sum(scores[self.humans:])
            scores[self.humans:]=[combined]*len(self.bot_levels)
        return scores

    def check_elimination(self,p):
        if p<0 or self.owned(p): return
        self.players[p]['alive']=False; self.units=[u for u in self.units if u['p']!=p]; self.message(NATIONS[p][0]+' разгромлен.')

    def check_win(self):
        if self.winner is not None:
            return
        if self.scenario=='pass':
            forts=self.objective_cities()
            if len(forts)!=len(self.objectives) or any(not 0<=city['p']<self.humans for city in forts):
                self.winner=next((p for p in range(self.humans,len(self.players)) if self.players[p]['alive']),self.humans)
                self.victory_reason='pass_lost'
                return
        if self.scenario in ('recon','convoy','depot'):
            living=[p for p in range(self.humans) if self.players[p]['alive']]
            complete=all(point['done'] for point in self.mission_points) if self.scenario!='depot' else (
                len(self.objective_cities())==len(self.objectives)
                and all(0<=city['p']<self.humans for city in self.objective_cities()))
            if not living or (self.scenario=='convoy' and not any(
                    unit['id'] in self.mission_units for unit in self.units)):
                self.winner=self.humans
                self.victory_reason='convoy_lost' if living else 'team_lost'
            elif complete:
                self.winner=living[0]
                self.victory_reason='mission_complete'
            return
        alive=[p for p in range(len(self.players)) if self.players[p]['alive']]
        if alive and all(self.allied(alive[0],p) for p in alive):
            if self.scenario!='capital' or alive[0]>=self.humans:
                self.winner=alive[0]

    def vision_radius(self,obj):
        kind=obj.get('kind')
        if kind and kind!='settler':
            point=self.control_point(obj['pos'])
            if point and point['kind']=='tower':
                return TOWER_VISION
        return 3 if kind=='scout' else 2

    def visible(self,p):
        result=set()
        objects=[u for u in self.units if self.allied(p,u['p'])]+[c for c in self.cities if self.allied(p,c['p'])]
        for obj in objects:
            radius=self.vision_radius(obj)
            x,y=obj['pos']
            result.update(vision_area(x,y,radius,self.width,self.height))
        return {cell for cell in result if cell in self.tiles}

    def _remember(self,player,area):
        seen=self._seen[player]
        newly_seen={cell for cell in area if cell not in seen and cell in self.tiles}
        self._seen[player].update(newly_seen)
        self.players[player]['seen'].extend(map(list,sorted(newly_seen)))

    def reveal(self,obj):
        if obj['p']<0:
            return
        x,y=obj['pos']
        radius=self.vision_radius(obj)
        area=vision_area(x,y,radius,self.width,self.height)
        for player in range(len(self.players)):
            if self.allied(player,obj['p']):
                self._remember(player,area)

    def update_vision(self):
        for player in range(len(self.players)):
            self._remember(player,self.visible(player))

    def turn_review(self,player,forecast=None):
        if forecast is None:
            forecast=self.economy_forecast(player)
        for city,*_ in forecast['cities']:
            plan=forecast['food_by_city'][city['id']]
            queue=city['queue']
            if queue is None:
                yield city,'Без заказа','Выберите, что производить.'
            if city.get('reserve'):
                if self.deployment_tile(city) is None:
                    yield city,'Отряд готов','Освободите соседнюю клетку для размещения.'
                else:
                    yield city,'Отряд готов','Откройте город и разместите отряд.'
            if plan['balance']<0:
                yield city,'Дефицит еды',f"Расход выше урожая на {-plan['balance']}. Остаток после хода: {plan['after']}."

    def settlement_route(self,settler,visible):
        player=settler['p']
        start=tuple(settler['pos'])
        known=self._seen[player]
        occupied={tuple(unit['pos']) for unit in self.units if unit is not settler}
        centers=[tuple(city['pos']) for city in self.cities]
        own=[tuple(city['pos']) for city in self.owned(player)]
        enemies=[tuple(unit['pos']) for unit in self.units
                 if not self.allied(player,unit['p']) and tuple(unit['pos']) in visible]
        visited={start:(0,None)}
        pending=deque([start])
        best=None
        while pending:
            pos=pending.popleft()
            steps,first=visited[pos]
            if (not any(distance(pos,city)<3 for city in centers)
                    and any(distance(pos,city)<=6 for city in own)
                    and not any(distance(pos,enemy)<=2 for enemy in enemies)
                    and all(cell in known for cell in self.neighbors(pos))):
                food,production,_,_=self.settlement_forecast(player,pos)
                water=sum(self.tiles[cell]=='water' for cell in self.neighbors(pos))
                merit=food['balance']*3+production*2+min(3,water)-steps*3
                if best is None or merit>best[0]:
                    best=(merit,pos,first)
            if steps>=6:
                continue
            for cell in self.neighbors(pos):
                if (cell in visited or cell not in known or cell in occupied or cell in centers
                        or TERRAIN[self.tiles[cell]][2]>=99
                        or any(distance(cell,enemy)<=1 for enemy in enemies)):
                    continue
                visited[cell]=(steps+1,first or cell)
                pending.append(cell)
        return best

    def ai_settle(self,unit,visible):
        plan=self.settlement_route(unit,visible)
        if plan is None:
            return
        _,destination,first=plan
        if first is None:
            self.found(unit['id'])
            return
        if self.act(unit['id'],first) and tuple(unit['pos'])==destination:
            self.found(unit['id'])

    def ai(self):
        if self.winner is not None:
            return
        p=self.active; diff=self.level(p); player=self.players[p]
        owned=self.owned(p)
        army_count=sum(unit['p']==p for unit in self.units)
        army_limit=min(2+len(owned)*3,sum(self.yields(city)[2] for city in owned))
        choices=[key for key in self.available(p) if key not in ('settler','scout')]
        settler_order=next((city for city in owned if city['queue']=='settler'),None)
        if (p>=self.humans and self.turn>=5 and len(owned)<(2 if diff==0 else 4 if diff==3 else 3)
                and not settler_order and army_count>=2 and player['gold']>=35
                and not any(unit['p']==p and unit['kind']=='settler' for unit in self.units)):
            visible=self.visible(p)
            for city in sorted(owned,key=lambda city:self.yields(city)[1],reverse=True):
                candidate={'kind':'settler','p':p,'pos':city['pos']}
                if self.settlement_route(candidate,visible):
                    self.set_queue(city['id'],'settler')
                    settler_order=city
                    break
        for city in owned:
            if city is settler_order:
                continue
            buildings=self.building_options(city)
            if army_count<army_limit:
                if not city['queue'] or (city['queue'] in TROOPS and not city['progress']):
                    self.set_queue(city['id'],self.rng.choice(choices))
                if player['gold']>(70 if diff==3 else 100) and diff>0 and self.rush(city['id']) and city['queue'] in TROOPS:
                    army_count+=1
            else:
                food_plan=self.food_forecast(city,self.yields(city)[0])
                priority=('pier','farm','mine','forge','market','library','walls') if food_plan['balance']<=0 and not food_plan['at_capacity'] else (
                    'mine','forge','market','pier','library','walls','farm')
                if city['queue'] not in buildings:
                    self.set_queue(city['id'],next((key for key in priority if key in buildings),None))
        settler=next((unit for unit in self.units if unit['p']==p and unit['kind']=='settler'),None)
        guards=[unit for unit in self.units if unit['p']==p and unit['kind'] in CITY_CAPTURERS]
        guard=min(guards,key=lambda unit:distance(unit['pos'],settler['pos'])) if diff>=2 and settler and guards else None
        visible=self.visible(p)
        enemies=[unit for unit in self.units if not self.allied(p,unit['p']) and tuple(unit['pos']) in visible]
        defense={}
        if diff>=2:
            reserves=[unit for unit in guards if unit is not guard]
            threatened=[city for city in owned if any(distance(city['pos'],enemy['pos'])<=4 for enemy in enemies)]
            for city in sorted(threatened,key=lambda c:(not c.get('capital'),c['hp']))[:1 if diff==2 else 2]:
                if not reserves:
                    break
                defender=min(reserves,key=lambda unit:distance(unit['pos'],city['pos']))
                defense[defender['id']]=city
                reserves.remove(defender)
        control_cells=[tuple(point['pos']) for point in self.control_points]
        for unit in list(self.units):
            if self.winner is not None:
                break
            if unit['p']!=p or unit not in self.units or (diff==0 and self.rng.random()<.23):
                continue
            visible=self.visible(p)
            if unit['kind']=='settler':
                self.ai_settle(unit,visible)
                continue
            discovered=self._seen[p]
            enemies=[u for u in self.units if not self.allied(p,u['p']) and tuple(u['pos']) in visible]
            cities=[c for c in self.cities if not self.allied(p,c['p']) and tuple(c['pos']) in discovered]
            if diff>=2 and unit['hp']*100<TROOPS[unit['kind']][1]*35 and owned:
                shelter=min(owned,key=lambda city:distance(unit['pos'],city['pos']))
                self.ai_approach(unit,shelter['pos'],visible)
                continue
            if unit['id'] in defense:
                city=defense[unit['id']]
                close=[enemy for enemy in enemies if distance(enemy['pos'],city['pos'])<=2]
                if not self.ai_attack(unit,close,visible):
                    self.ai_approach(unit,city['pos'],visible)
                continue
            if self.ai_attack(unit,enemies+cities,visible):
                continue

            reach=self.reachable(unit)
            if len(reach)<2:
                continue
            if unit is guard and settler in self.units:
                start=tuple(unit['pos'])
                goal=settler['pos']
                if distance(start,goal)>2:
                    nearest=min((pos for pos in reach if pos in visible),key=lambda pos:(distance(pos,goal),reach[pos]))
                    if nearest!=start:
                        self.act(unit['id'],nearest)
                continue
            if control_cells and not any(distance(unit['pos'],enemy['pos'])<=3 for enemy in enemies):
                if tuple(unit['pos']) in control_cells:
                    continue
                if unit['kind'] in ('scout','warrior','guard','rider'):
                    free=[pos for pos in control_cells if pos in reach and pos in visible]
                    if free and self.act(unit['id'],min(free,key=lambda pos:reach[pos])):
                        continue
            # Siege units prefer a live target over a city they cannot capture.
            strategic=enemies+[c for c in cities if c['hp']>1 or unit['kind'] in CITY_CAPTURERS]
            start=tuple(unit['pos'])
            targets=sorted((obj['pos'] for obj in strategic),key=lambda pos:distance(start,pos))
            for target in targets:
                options=[pos for pos in reach if pos in visible and distance(pos,target)<distance(start,target)]
                if options:
                    move=min(options,key=lambda pos:(distance(pos,target),reach[pos]))
                    break
            else:
                # Explore from a reachable cell which exposes unknown tiles.
                move=max((pos for pos in reach if pos in visible),key=lambda pos:
                         (sum(cell in self.tiles and cell not in discovered for cell in
                              vision_area(*pos,3 if unit['kind']=='scout' else 2,self.width,self.height)),-reach[pos]))
            if move!=start and self.act(unit['id'],move):
                self.ai_attack(unit,enemies+cities,self.visible(p))
        self.end_turn()

    def ai_approach(self,unit,goal,visible):
        reach=self.reachable(unit)
        start=tuple(unit['pos'])
        move=min((pos for pos in reach if pos in visible),key=lambda pos:(distance(pos,goal),reach[pos]))
        if move!=start:
            self.act(unit['id'],move)

    def ai_attack(self,unit,targets,visible):
        best=None
        for target in targets:
            pos=tuple(target['pos'])
            if pos not in visible:
                continue
            result=self.combat_result(unit,pos)
            if not result:
                continue
            actual,_,reply,hp,attacker_hp,capture=result
            damage=max(0,actual['hp']-hp)
            if not damage and not capture:
                continue
            score=(capture or not hp, bool(attacker_hp), damage-reply)
            if best is None or score>best[0]:
                best=(score,pos)
        return best is not None and self.act(unit['id'],best[1])

    def save(self,path):
        data={k:v for k,v in self.__dict__.items() if k not in ('rng','tiles') and not k.startswith('_')}
        data['tiles']=[[x,y,t] for (x,y),t in self.tiles.items()]; data['version']=15; data['rng_state']=self.rng.getstate()
        with open(path,'w',encoding='utf-8') as f: json.dump(data,f,ensure_ascii=False)

    def validate_loaded_game(self):
        if (self.humans not in (1,2) or not self.humans<len(self.players)<=len(NATIONS)
                or self.active not in range(len(self.players)) or self.difficulty not in range(len(DIFFICULTIES))
                or (self.winner is not None and self.winner not in range(len(self.players)))
                or len(self.bot_levels)!=len(self.players)-self.humans
                or any(level not in range(len(DIFFICULTIES)) for level in self.bot_levels)):
            raise ValueError('Некорректный состав партии')
        if (self.scenario not in (None,*CAMPAIGN_ORDER) or not self.tiles
                or any(kind not in TERRAIN for kind in self.tiles.values())):
            raise ValueError('Некорректная карта или сценарий')
        if self.campaign is not None:
            chapter=self.campaign['chapter']
            if (self.campaign['act']!=1 or chapter not in range(len(CAMPAIGN_ORDER))
                    or self.scenario!=CAMPAIGN_ORDER[chapter] or type(self.campaign['seed']) is not int
                    or self.campaign['aid'] not in (CAMPAIGN_AID if self.scenario=='capital' else (None,))):
                raise ValueError('Некорректное задание кампании')
        for point in self.mission_points:
            if tuple(point['pos']) not in self.tiles or not isinstance(point['name'],str) or type(point['done']) is not bool:
                raise ValueError('Некорректная цель задания')
        if any(type(uid) is not int for uid in self.mission_units):
            raise ValueError('Некорректный обоз')
        for unit in self.units:
            if unit['p'] not in range(len(self.players)) or unit['kind'] not in TROOPS or tuple(unit['pos']) not in self.tiles:
                raise ValueError('Некорректный отряд')
        for city in self.cities:
            if (city['p'] not in range(-1,len(self.players)) or tuple(city['pos']) not in self.tiles
                    or any(building not in BUILDINGS for building in city['buildings'])
                    or any(key not in TROOPS and key not in BUILDINGS for key in city.get('orders',[]))
                    or any(key not in TROOPS for key in city.get('reserve',[]))
                    or (city['queue'] is not None and city['queue'] not in TROOPS and city['queue'] not in BUILDINGS)):
                raise ValueError('Некорректный город')
        for player in self.players:
            if ((player['research'] is not None and player['research'] not in TECHS)
                    or any(key not in TECHS for key in player.get('research_queue',[]))):
                raise ValueError('Некорректное исследование')
        control_cells=set()
        for point in self.control_points:
            pos=tuple(point['pos'])
            if (point['kind'] not in CONTROL_POINTS or pos in control_cells or pos not in self.tiles
                    or TERRAIN[self.tiles[pos]][2]>=99):
                raise ValueError('Некорректная контрольная точка')
            control_cells.add(pos)
        for marker in self.markers:
            if marker['kind'] not in TACTICAL_MARKERS or tuple(marker['pos']) not in self.tiles:
                raise ValueError('Некорректная метка команды')

    @classmethod
    def load(cls,path):
        with open(path,encoding='utf-8') as handle:
            data=json.load(handle)
        try:
            return cls.from_save_data(data)
        except (AttributeError,IndexError,KeyError,TypeError,OverflowError) as exc:
            raise ValueError('Неполные или повреждённые данные сохранения') from exc

    @classmethod
    def from_save_data(cls,data):
        version=data.pop('version')
        if version not in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15): raise ValueError('Неизвестная версия сохранения')
        state=data.pop('rng_state'); obj=cls.__new__(cls); obj.__dict__.update(data)
        obj.tiles={(x,y):t for x,y,t in data['tiles']}; obj.rng=random.Random()
        obj.__dict__.setdefault('width',max(x for x,y in obj.tiles)+1)
        obj.__dict__.setdefault('height',max(y for x,y in obj.tiles)+1)
        obj.__dict__.setdefault('bot_levels',[obj.difficulty]*(len(obj.players)-obj.humans))
        obj.__dict__.setdefault('bot_allies',False)
        obj.__dict__.setdefault('scenario',None)
        obj.__dict__.setdefault('campaign',None)
        obj.__dict__.setdefault('objectives',[])
        obj.__dict__.setdefault('capital_capture',None)
        obj.__dict__.setdefault('markers',[])
        obj.__dict__.setdefault('control_points',[])
        obj.__dict__.setdefault('mission_points',[])
        obj.__dict__.setdefault('mission_units',[])
        if version<15 and obj.campaign is not None:
            obj.campaign.update(act=1,chapter={0:1,1:4}[obj.campaign['chapter']])
        obj.validate_loaded_game()
        obj._seen=[{tuple(cell) for cell in p['seen'] if tuple(cell) in obj.tiles} for p in obj.players]
        for player,seen in zip(obj.players,obj._seen):
            player['seen']=[cell for cell in player['seen'] if tuple(cell) in seen]
        obj.update_vision()
        obj.__dict__.setdefault('events',[])
        obj.__dict__.setdefault('event_cursor',[0,0])
        obj.__dict__.setdefault('next_event_id',1)
        obj.__dict__.setdefault('economy_log',[[] for _ in obj.players])
        obj.__dict__.setdefault('sites',[])
        obj.__dict__.setdefault('max_turns',180)
        obj.__dict__.setdefault('timer',0)
        for c in obj.cities:
            if version<12 and 0<=c['p']<obj.humans and c['queue'] in TROOPS and c['progress']>=obj.cost(c['queue']):
                c.setdefault('reserve',[]).append(c['queue'])
                c['queue']=None
                c['progress']=0
            c.setdefault('capital',tuple(c['pos']) in {(x,y) for x in (4,obj.width-5) for y in (4,obj.height-5)})
        for pl in obj.players:
            if pl['research'] is None:
                pl['research']=next(k for k,v in TECHS.items() if k not in pl['tech'] and all(t in pl['tech'] for t in v[2]))
        def tuples(v): return tuple(tuples(x) for x in v) if isinstance(v,list) else v
        obj.rng.setstate(tuples(state)); return obj

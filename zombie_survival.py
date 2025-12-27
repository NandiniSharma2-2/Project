"""
Zombie Survival: Blocky Edition - Single-file Pygame project
2.5D Isometric-ish visuals with procedural sound and vibrant graphics.

How to run:
1. Install Python 3.8+
2. Install pygame: pip install pygame
3. Run: python zombie_survival.py

Controls:
- WASD: Move
- Mouse: Aim
- Left Click: Shoot
- LEFT CTRL or C: Crouch (Steady aim, lower profile)
- R: Restart (when dead or won)
- M: Toggle Music
- SPACE: Start Game (in Menu)
- LEFT/RIGHT: Change Selection (in Menu)
- UP/DOWN: Change Category (in Menu)
"""

import math
import random
import sys
import struct
import pygame
from pygame.math import Vector2

# === Configuration ===
WORLD_W, WORLD_H = 1600, 1200
WIDTH, HEIGHT = 960, 640
FPS = 60

# Gameplay Balances
BULLET_SPEED = 900
ZOMBIE_BASE_SPEED = 65  
SPAWN_MARGIN = 100
WAVE_INTERVAL = 5.0
MAX_WAVES = 10 

# Visual Settings
HIGH_DEF = True
BLOOD_STAY_TIME = 20
LIGHT_QUALITY = 2 

# Colors
C_BG = (12, 10, 15)
C_GRASS_BASE = (40, 100, 40)     
C_GRASS_DARK = (30, 80, 30)
C_DIRT = (70, 60, 50)
C_PATH_BASE = (90, 85, 80)
C_ROAD = (50, 50, 55)      
C_WALL_TOP = (80, 80, 85)
C_WALL_SIDE = (50, 50, 55)       
C_TREE_LEAVES = (20, 50, 30)     
C_TREE_TRUNK = (50, 35, 15)
C_ROCK = (80, 80, 85)
C_GRAVE = (100, 100, 110)
C_WATER = (50, 80, 150)
C_BLOOD = (160, 10, 10)
C_DARKNESS = (6, 6, 12, 210)     
C_FLASHLIGHT = (255, 240, 190)

TILE_SIZE = 64
MAP_COLS = WORLD_W // TILE_SIZE
MAP_ROWS = WORLD_H // TILE_SIZE

# === Sound Synthesis (Procedural Audio) ===
class SoundManager:
    def __init__(self):
        self.enabled = False
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            self.enabled = True
        except Exception as e:
            print(f"Audio init failed: {e}")
            return

        # Generate SFX
        self.shoot_sound = self.make_gunshot()
        self.hit_sound = self.make_impact()
        self.groan_sounds = [self.make_groan(0.8 + i*0.1) for i in range(3)]
        self.breath_sound = self.make_breath()
        self.shell_sound = self.make_shell_drop()
        self.speech_sound = self.make_speech()
        self.scream_sound = self.make_scream() # New scream sound
        
        # Generate Music
        print("Generating instrumental soundtrack...")
        self.music_track = self.generate_music_loop()
        self.music_playing = True
        if self.music_track:
            self.music_track.set_volume(0.5)
            self.music_track.play(loops=-1)

    def toggle_music(self):
        if not self.enabled or not self.music_track: return
        if self.music_playing:
            self.music_track.stop()
            self.music_playing = False
        else:
            self.music_track.play(loops=-1)
            self.music_playing = True

    # --- Synthesis Helpers ---
    def generate_wave(self, n_samples, func):
        buf = bytearray()
        for i in range(n_samples):
            t = i / 44100.0
            val = func(t, i)
            ival = int(max(-1, min(1, val)) * 32767)
            packed = struct.pack('<h', ival)
            buf += packed + packed # Stereo
        return buf

    def make_gunshot(self):
        def func(t, i):
            thump = math.sin(2 * math.pi * 60 * t) * math.exp(-t * 20)
            crack = math.sin(2 * math.pi * (400 - t*800) * t) * math.exp(-t * 40)
            noise = (random.random() - 0.5) * math.exp(-t * 30)
            return (thump * 0.8 + crack * 0.4 + noise * 0.3)
        return pygame.mixer.Sound(buffer=self.generate_wave(int(0.4 * 44100), func))

    def make_impact(self):
        def func(t, i):
            env = math.exp(-t * 15)
            return (random.random() - 0.5) * env * 0.4
        return pygame.mixer.Sound(buffer=self.generate_wave(int(0.15 * 44100), func))

    def make_shell_drop(self):
        def func(t, i):
            freq = 2000
            env = math.exp(-t * 40)
            return math.sin(2 * math.pi * freq * t) * env * 0.1
        return pygame.mixer.Sound(buffer=self.generate_wave(int(0.1 * 44100), func))

    def make_breath(self):
        def func(t, i):
            mod = math.sin(2 * math.pi * 5 * t) 
            noise = (random.random() - 0.5) * 0.3
            return (math.sin(2 * math.pi * 80 * t) + noise) * mod * math.exp(-t*2)
        return pygame.mixer.Sound(buffer=self.generate_wave(int(1.0 * 44100), func))

    def make_groan(self, pitch_mod):
        def func(t, i):
            freq = 70 * pitch_mod + math.sin(t*8)*5
            wave = math.sin(2 * math.pi * freq * t)
            rough = (random.random() - 0.5) * 0.2
            env = math.sin(t * math.pi / 0.8) 
            return (wave + rough) * env * 0.3
        return pygame.mixer.Sound(buffer=self.generate_wave(int(0.8 * 44100), func))

    def make_speech(self):
        # Garbled low pitch speech sound
        def func(t, i):
            freq = 150 + math.sin(t * 30) * 50 # Varying pitch
            formant = math.sin(2 * math.pi * freq * t)
            mod = math.sin(2 * math.pi * 10 * t) # Tremolo
            env = math.exp(-t * 3)
            return formant * mod * env * 0.5
        return pygame.mixer.Sound(buffer=self.generate_wave(int(1.0 * 44100), func))

    def make_scream(self):
        # High pitched noise/scream for pain
        def func(t, i):
            freq = 800 * math.exp(-t * 2) 
            carrier = math.sin(2 * math.pi * freq * t)
            mod = math.sin(2 * math.pi * 50 * t) * 0.5 + 0.5
            noise = (random.random() - 0.5) * 0.8
            wave = (carrier * 0.3 + noise * 0.7) * mod
            env = math.exp(-t * 5)
            return wave * env
        return pygame.mixer.Sound(buffer=self.generate_wave(int(0.6 * 44100), func))

    def generate_music_loop(self):
        duration = 14.0 
        rate = 44100
        n_samples = int(duration * rate)
        raw_data = [0.0] * n_samples
        
        # Bass Pad
        for i in range(n_samples):
            t = i / rate
            freq = 55.0 
            if t > 3.5: freq = 43.6 
            if t > 7.0: freq = 65.4 
            if t > 10.5: freq = 49.0 
            val = abs(2 * (t * freq - math.floor(t * freq + 0.5))) * 2 - 1 
            raw_data[i] += val * 0.15

        # Arpeggio
        notes = [220, 261, 329, 261, 220, 196, 220, 329] 
        note_dur = 0.4
        cursor = 0.0
        idx = 0
        while cursor < duration:
            f = notes[idx % len(notes)]
            if cursor > 3.5: f = notes[idx % len(notes)] * (43.6/55.0) 
            if cursor > 7.0: f = notes[idx % len(notes)] * (65.4/55.0) 
            if cursor > 10.5: f = notes[idx % len(notes)] * (49.0/55.0) 
            
            start_s = int(cursor * rate)
            len_s = int(note_dur * rate)
            
            for j in range(len_s):
                if start_s + j >= n_samples: break
                lt = j / rate
                vol = math.exp(-lt * 8)
                val = math.sin(2 * math.pi * f * lt) * vol
                if start_s + j + 8000 < n_samples:
                    raw_data[start_s + j + 8000] += val * 0.1
                raw_data[start_s + j] += val * 0.2
            cursor += note_dur
            idx += 1

        buf = bytearray()
        for s in raw_data:
            val = int(max(-0.8, min(0.8, s)) * 32767)
            packed = struct.pack('<h', val)
            buf += packed + packed
        return pygame.mixer.Sound(buffer=buf)

    def play(self, sound_name):
        if not self.enabled: return
        if sound_name == 'shoot': self.shoot_sound.play()
        elif sound_name == 'hit': self.hit_sound.play()
        elif sound_name == 'shell': self.shell_sound.play()
        elif sound_name == 'speech': self.speech_sound.play()
        elif sound_name == 'scream': self.scream_sound.play()
        elif sound_name == 'groan': 
            random.choice(self.groan_sounds).play()
        elif sound_name == 'breath':
            self.breath_sound.play()

# === Utility Functions ===

def clamp(v, a, b): 
    return max(a, min(b, v))

def world_to_screen(pos, camera):
    return Vector2(pos) - camera + Vector2(WIDTH/2, HEIGHT/2)

def screen_to_world(pos, camera):
    return Vector2(pos) + camera - Vector2(WIDTH/2, HEIGHT/2)

# === Particle System ===

class Particle:
    def __init__(self, pos, vel, life, color, size, decay=True):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size
        self.decay = decay
        self.z = pos.y 

    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.9 
        self.life -= dt
        self.z = self.pos.y 

    def draw(self, surf, camera):
        p = world_to_screen(self.pos, camera)
        if not (-10 < p.x < WIDTH+10 and -10 < p.y < HEIGHT+10): return
        
        sz = self.size
        if self.decay:
            sz = max(1, int(self.size * (self.life / self.max_life)))
        if sz > 0:
            pygame.draw.circle(surf, self.color, (int(p.x), int(p.y)), int(sz))

class ShellCasing(Particle):
    def __init__(self, pos, vel):
        super().__init__(pos, vel, 3.0, (220, 180, 50), 3, False)
        self.bounce = 2
        
    def update(self, dt):
        self.pos += self.vel * dt
        self.vel *= 0.85
        self.life -= dt
        if self.vel.length() < 10 and self.bounce > 0:
            self.bounce -= 1
            # Little bounce movement visual not strictly physics
            self.vel = Vector2(random.uniform(-20,20), random.uniform(-20,20))

    def draw(self, surf, camera):
        p = world_to_screen(self.pos, camera)
        if not (-10 < p.x < WIDTH+10 and -10 < p.y < HEIGHT+10): return
        pygame.draw.rect(surf, self.color, (p.x, p.y, 4, 2))

class BloodStain:
    def __init__(self, pos, size):
        self.pos = Vector2(pos)
        self.size = size
        self.life = BLOOD_STAY_TIME
        self.points = []
        for i in range(8):
            ang = random.random() * 6.28
            dist = random.random() * self.size
            self.points.append(self.pos + Vector2(math.cos(ang), math.sin(ang)) * dist)

    def draw(self, surf, camera):
        scr_points = [world_to_screen(p, camera) for p in self.points]
        if not (-50 < scr_points[0].x < WIDTH+50 and -50 < scr_points[0].y < HEIGHT+50): return
        
        alpha = int(clamp(self.life / 3.0, 0, 1) * 180)
        if alpha > 0:
            s = pygame.Surface((self.size*3, self.size*3), pygame.SRCALPHA)
            local_pts = [(p.x - scr_points[0].x + self.size*1.5, p.y - scr_points[0].y + self.size*1.5) for p in scr_points]
            pygame.draw.polygon(s, (*C_BLOOD, alpha), local_pts)
            surf.blit(s, (scr_points[0].x - self.size*1.5, scr_points[0].y - self.size*1.5))

# === Game Entities ===

class Bullet:
    def __init__(self, pos, vel):
        self.pos = Vector2(pos)
        self.vel = Vector2(vel)
        self.alive = True
        self.life = 1.5

    def update(self, dt, obstacles):
        self.life -= dt
        if self.life <= 0: self.alive = False
        self.pos += self.vel * dt
        for o in obstacles:
            if o.rect.collidepoint(self.pos.x, self.pos.y):
                self.alive = False
                return True
        return False

    def draw(self, surf, camera):
        p = world_to_screen(self.pos, camera)
        draw_y = p.y - 30 
        pygame.draw.line(surf, (255, 255, 100), (p.x, draw_y), (p.x - self.vel.x*0.03, draw_y - self.vel.y*0.03), 3)

class Player:
    TYPES = ['Survivor', 'Scout', 'Heavy']
    
    def __init__(self, pos, kind=0):
        self.pos = Vector2(pos)
        self.vel = Vector2(0,0)
        self.kind = kind # 0=Survivor, 1=Scout, 2=Heavy
        
        # Stats based on kind
        if kind == 0: # Survivor
            self.speed_base = 180
            self.max_health = 100
            self.fire_rate = 0.2
        elif kind == 1: # Scout
            self.speed_base = 240
            self.max_health = 70
            self.fire_rate = 0.15
        else: # Heavy
            self.speed_base = 130
            self.max_health = 180
            self.fire_rate = 0.12 # Fast Auto
            
        self.health = self.max_health
        self.angle = 0
        self.fire_cd = 0.0
        self.recoil = 0.0
        self.radius = 20
        self.anim_timer = 0
        self.facing_right = True
        self.crouching = False

    def update(self, dt, obstacles):
        keys = pygame.key.get_pressed()
        
        # Crouch Control
        self.crouching = keys[pygame.K_LCTRL] or keys[pygame.K_c]
        
        current_speed = self.speed_base * (0.5 if self.crouching else 1.0)
        
        mv = Vector2(0,0)
        if keys[pygame.K_w]: mv.y -= 1
        if keys[pygame.K_s]: mv.y += 1
        if keys[pygame.K_a]: mv.x -= 1
        if keys[pygame.K_d]: mv.x += 1
        
        if mv.length_squared() > 0:
            mv = mv.normalize() * current_speed
            self.anim_timer += dt * (10 if not self.crouching else 6)
        else:
            self.anim_timer = 0
            
        self.pos += mv * dt
        
        # Collision
        player_rect = pygame.Rect(self.pos.x-10, self.pos.y-10, 20, 20)
        for o in obstacles:
            if player_rect.colliderect(o.rect):
                if mv.length() > 0: self.pos -= mv * dt

        self.pos.x = clamp(self.pos.x, 20, WORLD_W-20)
        self.pos.y = clamp(self.pos.y, 20, WORLD_H-20)

        # Aiming
        mouse = pygame.mouse.get_pos()
        center = Vector2(WIDTH/2, HEIGHT/2)
        aim_vec = Vector2(mouse) - center
        self.angle = math.atan2(aim_vec.y, aim_vec.x)
        self.facing_right = abs(self.angle) < 1.57

        if self.fire_cd > 0: self.fire_cd -= dt
        # Crouch improves recoil recovery
        recoil_recovery = 2.0 if self.crouching else 1.0
        if self.recoil > 0: self.recoil -= dt * recoil_recovery

    def draw(self, surf, camera):
        p = world_to_screen(self.pos, camera)
        
        # Colors based on class
        c_skin = (230, 190, 160)
        c_shirt = (40, 50, 90) # Blue
        c_pants = (30, 30, 40) 
        
        if self.kind == 1: # Scout
            c_shirt = (60, 80, 40) # Green
            c_pants = (50, 40, 30)
        elif self.kind == 2: # Heavy
            c_shirt = (30, 30, 30) # Black
            c_pants = (20, 20, 25)
            
        c_hair = (80, 50, 30)
        c_belt = (20, 20, 20)
        c_backpack = (100, 70, 40)
        
        # Crouch Visuals
        height_mod = 12 if self.crouching else 0
        bob = math.sin(self.anim_timer) * (1 if self.crouching else 2)
        breath = math.sin(pygame.time.get_ticks() * 0.005) * 1 # Breathing
        
        # Shadow
        pygame.draw.ellipse(surf, (0,0,0,100), (p.x-12, p.y-4, 24, 8))
        
        # Legs (Compressed if crouching)
        stride = math.sin(self.anim_timer) * 6
        leg_h = 8 if self.crouching else 16
        pygame.draw.rect(surf, c_pants, (p.x-4, p.y-leg_h+stride, 4, leg_h))
        pygame.draw.rect(surf, c_pants, (p.x, p.y-leg_h-stride, 4, leg_h))
        
        # Torso (Lowered)
        body_y = p.y - 18 - leg_h + bob + (height_mod//2) + breath
        body_rect = pygame.Rect(p.x - 7, body_y, 14, 20)
        pygame.draw.rect(surf, c_shirt, body_rect)

        # Belt
        pygame.draw.rect(surf, c_belt, (p.x-7, body_rect.bottom - 4, 14, 4))
        pygame.draw.rect(surf, (150,150,150), (p.x-2, body_rect.bottom - 4, 4, 4)) 

        # Backpack
        bp_x = p.x - 12 if self.facing_right else p.x + 2
        pygame.draw.rect(surf, c_backpack, (bp_x, body_rect.top + 2, 6, 14))
        
        # Head
        head_y = body_rect.top - 12
        pygame.draw.rect(surf, c_skin, (p.x-7, head_y, 14, 14)) 
        pygame.draw.rect(surf, c_hair, (p.x-8, head_y-4, 16, 6)) 
        
        # Sideburns
        if not self.facing_right:
             pygame.draw.rect(surf, c_hair, (p.x-8, head_y-4, 4, 14)) 
        else:
             pygame.draw.rect(surf, c_hair, (p.x+4, head_y-4, 4, 14)) 
             
        # Eyes
        eye_x = p.x + (2 if self.facing_right else -6)
        pygame.draw.rect(surf, (255,255,255), (eye_x, head_y+4, 4, 4))
        pygame.draw.rect(surf, (0,0,0), (eye_x + (1 if self.facing_right else 0), head_y+5, 2, 2))

        # Arms & Gun (Lowered with body)
        arm_y = body_rect.top + 6
        
        gun_len = 16
        gun_dx = math.cos(self.angle) * gun_len
        gun_dy = math.sin(self.angle) * gun_len
        
        pygame.draw.line(surf, c_skin, (p.x, arm_y), (p.x + gun_dx*0.5, arm_y + gun_dy*0.5 + 5), 4)
        
        gun_start = (p.x + gun_dx*0.5, arm_y + gun_dy*0.5 + 5)
        gun_end = (p.x + gun_dx*1.2, arm_y + gun_dy*1.2 + 5)
        pygame.draw.line(surf, (50,50,50), gun_start, gun_end, 5)
        
        if self.recoil > 0.05:
            # Dynamic flash
            flash_sz = random.randint(5, 12)
            pygame.draw.circle(surf, (255,255,100), (int(gun_end[0]), int(gun_end[1])), flash_sz)
            pygame.draw.circle(surf, (255,255,255), (int(gun_end[0]), int(gun_end[1])), int(flash_sz/2))


class Zombie:
    PHRASES = ["BRAINS...", "JOIN US...", "SO COLD...", "FLESH...", "RUN...", "HUNGRY...", "PAIN..."]
    
    def __init__(self, pos, kind=0, font=None, sound=None):
        self.pos = Vector2(pos)
        self.kind = kind
        self.speed = ZOMBIE_BASE_SPEED * [1.0, 1.3, 0.6][kind]
        self.health = [100, 60, 300][kind]
        self.max_health = self.health
        self.radius = 20
        self.aggro = False
        self.anim_timer = random.random() * 100
        self.facing_right = random.choice([True, False])
        self.height_var = random.randint(-4, 2)
        self.width_var = random.randint(-2, 2)
        
        # Speech
        self.font = font
        self.sound_mgr = sound
        self.text_timer = 0
        self.curr_text = ""
        self.text_surf = None

    def update(self, dt, player_pos, obstacles):
        dist = self.pos.distance_to(player_pos)
        
        # Text Logic
        if self.text_timer > 0:
            self.text_timer -= dt
        elif self.aggro and random.random() < 0.003: # Slight increase for better chance
            self.curr_text = random.choice(self.PHRASES)
            self.text_timer = 2.0
            if self.font:
                self.text_surf = self.font.render(self.curr_text, True, (200, 50, 50))
            if self.sound_mgr:
                self.sound_mgr.play('speech')

        if dist < 450 or self.health < self.max_health:
            self.aggro = True
        
        if self.aggro:
            direction = (player_pos - self.pos)
            if direction.x > 0: self.facing_right = True
            else: self.facing_right = False
            
            if direction.length() > 0:
                direction = direction.normalize()
            
            avoid = Vector2(0,0)
            rect = pygame.Rect(self.pos.x-20, self.pos.y-20, 40, 40)
            for o in obstacles:
                if rect.colliderect(o.rect):
                    wall_center = Vector2(o.rect.centerx, o.rect.centery)
                    diff = self.pos - wall_center
                    if diff.length() > 0:
                        avoid += diff.normalize() * 3.0
            
            final_dir = (direction + avoid).normalize() if (direction+avoid).length() > 0 else direction
            self.pos += final_dir * self.speed * dt
            
            self.anim_timer += dt * 8
        else:
            self.anim_timer += dt * 2 

    def draw(self, surf, camera):
        p = world_to_screen(self.pos, camera)
        if not (-50 < p.x < WIDTH+50 and -50 < p.y < HEIGHT+50): return

        # === 2.5D Zombie ===
        c_skin = (60, 100, 60) 
        c_suit = (100, 80, 60) 
        if self.kind == 1: c_suit = (60, 60, 100) 
        if self.kind == 2: c_skin = (40, 70, 40) 
        
        scale = 1.0
        if self.kind == 2: scale = 1.3
        
        bob = math.sin(self.anim_timer) * 3
        breath = math.sin(pygame.time.get_ticks() * 0.007) * 2
        
        # Shadow
        pygame.draw.ellipse(surf, (0,0,0,100), (p.x-10*scale, p.y-4, 20*scale, 8))

        # Legs
        stride = math.sin(self.anim_timer) * 5
        pygame.draw.rect(surf, c_suit, (p.x-4*scale, p.y-14*scale+stride, 4*scale, 14*scale))
        pygame.draw.rect(surf, c_suit, (p.x, p.y-14*scale-stride, 4*scale, 14*scale))
        
        # Body
        body_h = (24 + self.height_var) * scale
        body_w = (16 + self.width_var) * scale
        body_rect = pygame.Rect(p.x - body_w//2, p.y - 14*scale - body_h + bob + breath, body_w, body_h)
        pygame.draw.rect(surf, c_suit, body_rect)
        
        # Torn Clothes Detail
        pygame.draw.rect(surf, c_skin, (body_rect.left + 2, body_rect.top + 6, 4, 4)) # Hole in suit

        # Head
        head_sz = 16 * scale
        head_y = body_rect.top - head_sz + 2
        pygame.draw.rect(surf, c_skin, (p.x - head_sz//2, head_y, head_sz, head_sz))
        
        # Arms
        arm_y = body_rect.top + 4
        flip = 1 if self.facing_right else -1
        # Reaching out
        pygame.draw.line(surf, c_suit, (p.x, arm_y), (p.x + 16*scale*flip, arm_y), int(4*scale))
        pygame.draw.line(surf, c_skin, (p.x + 16*scale*flip, arm_y), (p.x + 20*scale*flip, arm_y), int(3*scale))

        # Eyes (Glowing)
        eye_x = p.x + (4 * scale * flip)
        eye_color = (255, 255, 100) if not self.aggro else (255, 50, 50)
        pygame.draw.rect(surf, eye_color, (eye_x - 4, head_y + 4, 3, 3))
        pygame.draw.rect(surf, eye_color, (eye_x + 1, head_y + 4, 5, 5)) 

        # Health bar
        if self.health < self.max_health:
            frac = self.health / self.max_health
            pygame.draw.rect(surf, (0,0,0), (p.x-10, p.y-body_h-head_sz-10, 20, 4))
            pygame.draw.rect(surf, (200,20,20), (p.x-9, p.y-body_h-head_sz-9, 18*frac, 2))
            
        # Creepy Text
        if self.text_timer > 0 and self.text_surf:
            alpha = int(min(255, self.text_timer * 200))
            self.text_surf.set_alpha(alpha)
            surf.blit(self.text_surf, (p.x - self.text_surf.get_width()//2, head_y - 20 - (2.0-self.text_timer)*10))

# === Map Object Classes ===

class RenderObj:
    def __init__(self, rect, y_sort):
        self.rect = rect
        self.y_sort = y_sort
        self.pos = Vector2(rect.x, rect.y)
    
    def draw(self, surf, cam):
        pass

class RenderWall(RenderObj):
    def __init__(self, rect, top_tex, side_tex):
        super().__init__(rect, rect.bottom)
        self.top = top_tex
        self.side = side_tex
        
    def draw(self, surf, cam):
        p = world_to_screen(self.pos, cam)
        pygame.draw.rect(surf, (40,40,45), (p.x, p.y - 20, TILE_SIZE, TILE_SIZE+20)) 
        surf.blit(self.side, (p.x, p.y - 20)) 
        surf.blit(self.top, (p.x, p.y - 40))

class RenderTree(RenderObj):
    def __init__(self, pos, dead=False):
        rect = pygame.Rect(pos[0], pos[1], 32, 32)
        super().__init__(rect, rect.bottom)
        self.center = Vector2(rect.centerx, rect.centery)
        self.dead = dead
        
    def draw(self, surf, cam):
        p = world_to_screen(self.center, cam)
        # Tree Shadow
        pygame.draw.ellipse(surf, (0,0,0,60), (p.x-16, p.y-10, 32, 10))
        # Trunk
        color = (40, 30, 20) if self.dead else C_TREE_TRUNK
        pygame.draw.rect(surf, color, (p.x-6, p.y-20, 12, 20))
        # Leaves
        if not self.dead:
            pygame.draw.polygon(surf, C_TREE_LEAVES, [(p.x-25, p.y-20), (p.x+25, p.y-20), (p.x, p.y-70)]) 
            pygame.draw.polygon(surf, (40, 90, 50), [(p.x-20, p.y-50), (p.x+20, p.y-50), (p.x, p.y-90)]) 
        else:
            # Dead branches
            pygame.draw.line(surf, color, (p.x, p.y-20), (p.x-15, p.y-40), 4)
            pygame.draw.line(surf, color, (p.x, p.y-20), (p.x+15, p.y-35), 4)
            pygame.draw.line(surf, color, (p.x, p.y-20), (p.x, p.y-60), 4)

class RenderRock(RenderObj):
    def __init__(self, pos):
        rect = pygame.Rect(pos[0], pos[1], 30, 20)
        super().__init__(rect, rect.bottom)
        self.center = Vector2(rect.centerx, rect.centery)
        # Random rock shape
        self.points = []
        for i in range(6):
            ang = (i / 6) * 6.28
            dist = random.uniform(10, 15)
            self.points.append((math.cos(ang)*dist, math.sin(ang)*dist * 0.7))

    def draw(self, surf, cam):
        p = world_to_screen(self.center, cam)
        screen_pts = [(p.x + pt[0], p.y + pt[1]) for pt in self.points]
        pygame.draw.polygon(surf, C_ROCK, screen_pts)
        # Highlight
        pygame.draw.lines(surf, (120,120,130), False, screen_pts[:3], 2)

class RenderLog(RenderObj):
    def __init__(self, pos, vertical):
        w, h = (12, 40) if vertical else (40, 12)
        rect = pygame.Rect(pos[0], pos[1], w, h)
        super().__init__(rect, rect.bottom)
        self.rect = rect
        self.vertical = vertical

    def draw(self, surf, cam):
        p = world_to_screen(self.pos, cam)
        pygame.draw.rect(surf, C_TREE_TRUNK, (p.x, p.y, self.rect.w, self.rect.h), border_radius=4)
        # Wood grain
        pygame.draw.rect(surf, (70, 50, 30), (p.x+2, p.y+2, self.rect.w-4, self.rect.h-4), border_radius=3)

class RenderGrave(RenderObj):
    def __init__(self, pos):
        rect = pygame.Rect(pos[0], pos[1], 24, 32)
        super().__init__(rect, rect.bottom)
        self.center = Vector2(rect.centerx, rect.centery)
        self.variant = random.randint(0, 1) # 0=Rounded, 1=Cross

    def draw(self, surf, cam):
        p = world_to_screen(self.center, cam)
        # Base
        pygame.draw.rect(surf, (60,60,65), (p.x-12, p.y-5, 24, 8)) 
        
        if self.variant == 0:
            # Rounded Stone
            pygame.draw.rect(surf, C_GRAVE, (p.x-10, p.y-35, 20, 30), border_top_left_radius=10, border_top_right_radius=10)
            # Text lines
            pygame.draw.line(surf, (80,80,85), (p.x-6, p.y-25), (p.x+6, p.y-25), 2)
            pygame.draw.line(surf, (80,80,85), (p.x-6, p.y-20), (p.x+6, p.y-20), 2)
        else:
            # Cross
            pygame.draw.rect(surf, C_GRAVE, (p.x-4, p.y-40, 8, 35)) # Vertical
            pygame.draw.rect(surf, C_GRAVE, (p.x-10, p.y-30, 20, 8)) # Horizontal

class RenderBush(RenderObj):
    def __init__(self, pos):
        rect = pygame.Rect(pos[0], pos[1], 32, 20)
        super().__init__(rect, rect.bottom)
        self.center = Vector2(rect.centerx, rect.centery)
        
    def draw(self, surf, cam):
        p = world_to_screen(self.center, cam)
        pygame.draw.circle(surf, C_GRASS_DARK, (int(p.x), int(p.y-5)), 18)
        pygame.draw.circle(surf, (60, 140, 60), (int(p.x-8), int(p.y-8)), 12)
        pygame.draw.circle(surf, (60, 140, 60), (int(p.x+8), int(p.y-8)), 12)

# === Main Game Class ===

class Game:
    MAP_TYPES = ['Forest', 'Graveyard', 'City Ruins']
    
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Zombie Survival HD")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 20, bold=True)
        self.big_font = pygame.font.SysFont("arial", 60, bold=True)
        self.speech_font = pygame.font.SysFont("arial", 14, bold=True)
        self.sound = SoundManager()
        
        # Textures
        self.grass_tex = self.create_texture(C_GRASS_BASE, 20, "grass")
        self.dirt_tex = self.create_texture(C_DIRT, 15, "dirt")
        self.path_tex = self.create_texture(C_PATH_BASE, 8, "stone")
        self.road_tex = self.create_solid_tex(C_ROAD)
        self.wall_top_tex = self.create_solid_tex(C_WALL_TOP)
        self.wall_side_tex = self.create_brick_tex(C_WALL_SIDE)
        
        # Pre-generate vignette
        self.vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.vignette.fill((0,0,0,0))
        # Inverse radial gradient roughly
        pygame.draw.rect(self.vignette, (0,0,0,80), (0,0,WIDTH,HEIGHT))
        # Punch hole
        pygame.draw.circle(self.vignette, (0,0,0,0), (WIDTH//2, HEIGHT//2), 350)
        
        # Menu State
        self.state = 'MENU' # MENU, GAME, GAMEOVER, VICTORY
        self.selected_map = 0
        self.selected_char = 0
        self.prox_timer = 0
        self.pain_timer = 0
        self.menu_row = 0
        self.menu_particles = [] 

    def create_solid_tex(self, color):
        s = pygame.Surface((TILE_SIZE, TILE_SIZE))
        s.fill(color)
        for _ in range(20):
            x, y = random.randint(0,63), random.randint(0,63)
            c = (min(255, color[0]+10), min(255, color[1]+10), min(255, color[2]+10))
            s.set_at((x,y), c)
        return s
        
    def create_brick_tex(self, color):
        s = pygame.Surface((TILE_SIZE, TILE_SIZE))
        s.fill(color)
        for y in range(0, 64, 16):
            offset = 0 if (y//16)%2==0 else 16
            pygame.draw.line(s, (40,40,40), (0,y), (64,y), 2)
            for x in range(offset, 64, 32):
                pygame.draw.line(s, (40,40,40), (x,y), (x,y+16), 2)
        return s

    def create_texture(self, color, noise_level, type="grass"):
        s = pygame.Surface((TILE_SIZE, TILE_SIZE))
        s.fill(color)
        for _ in range(120):
            x = random.randint(0, TILE_SIZE-1)
            y = random.randint(0, TILE_SIZE-1)
            shade = random.randint(-noise_level, noise_level)
            c = (clamp(color[0]+shade,0,255), clamp(color[1]+shade,0,255), clamp(color[2]+shade,0,255))
            pygame.draw.rect(s, c, (x,y,4,4)) 
        
        if type == "grass":
            # Flowers & Tufts
            for _ in range(4):
                x, y = random.randint(5,55), random.randint(5,55)
                # Dark tuft
                pygame.draw.rect(s, C_GRASS_DARK, (x,y,6,6))
        
        if type == "dirt":
            # Pebbles
            for _ in range(5):
                 x, y = random.randint(0,60), random.randint(0,60)
                 pygame.draw.rect(s, (60,50,40), (x,y,3,3))

        return s

    def start_game(self):
        self.player = Player((WORLD_W/2, WORLD_H/2), self.selected_char)
        self.camera = Vector2(self.player.pos)
        self.bullets = []
        self.zombies = []
        self.particles = []
        self.blood_stains = []
        self.obstacles = [] # list of RenderObj
        self.screen_shake = 0
        self.game_over = False
        self.victory = False
        self.state = 'GAME'
        
        self.generate_map(self.MAP_TYPES[self.selected_map])
        
        self.wave = 1
        self.wave_timer = 5.0
        self.spawn_zombies(4)

    def generate_map(self, map_type):
        self.tiles = [['grass' for _ in range(MAP_COLS)] for __ in range(MAP_ROWS)]
        
        if map_type == 'Graveyard':
            # Lots of dirt
            for y in range(MAP_ROWS):
                for x in range(MAP_COLS):
                    if random.random() < 0.6: self.tiles[y][x] = 'dirt'
        elif map_type == 'City Ruins':
            # Paved ground
            for y in range(MAP_ROWS):
                for x in range(MAP_COLS):
                    self.tiles[y][x] = 'road' if random.random() < 0.9 else 'dirt'

        # Paths / Roads
        walkers = []
        for _ in range(6):
            walkers.append({'x': MAP_COLS//2, 'y': MAP_ROWS//2, 'dir': random.randint(0,3), 'life': 600})
            
        for _ in range(600):
            for w in walkers:
                if w['life'] > 0:
                    tile = 'path'
                    if map_type == 'City Ruins': tile = 'road'
                    self.tiles[w['y']][w['x']] = tile
                    
                    if map_type != 'City Ruins' and random.random() < 0.02: self.tiles[w['y']][w['x']] = 'water'
                    
                    if w['dir'] == 0: w['y'] -= 1
                    elif w['dir'] == 1: w['y'] += 1
                    elif w['dir'] == 2: w['x'] -= 1
                    else: w['x'] += 1
                    
                    w['x'] = clamp(w['x'], 2, MAP_COLS-3)
                    w['y'] = clamp(w['y'], 2, MAP_ROWS-3)
                    if random.random() < 0.1: w['dir'] = random.randint(0,3)
                    w['life'] -= 1

        # Objects
        for y in range(1, MAP_ROWS-1):
            for x in range(1, MAP_COLS-1):
                t_here = self.tiles[y][x]
                
                # CITY GEN
                if map_type == 'City Ruins':
                    if t_here == 'road': continue
                    if random.random() < 0.4:
                        rect = pygame.Rect(x*TILE_SIZE, y*TILE_SIZE, TILE_SIZE, TILE_SIZE)
                        self.obstacles.append(RenderWall(rect, self.wall_top_tex, self.wall_side_tex))
                    elif random.random() < 0.05:
                        self.obstacles.append(RenderLog((x*TILE_SIZE+10, y*TILE_SIZE+20), True)) # Debris
                    continue

                # NATURE/GRAVEYARD GEN
                if t_here in ['grass', 'dirt']:
                    has_path = any(self.tiles[y+dy][x+dx] == 'path' for dy in [-1,0,1] for dx in [-1,0,1])
                    
                    if has_path and random.random() < 0.1:
                        # Wall
                        rect = pygame.Rect(x*TILE_SIZE, y*TILE_SIZE, TILE_SIZE, TILE_SIZE)
                        self.obstacles.append(RenderWall(rect, self.wall_top_tex, self.wall_side_tex))
                    elif random.random() < (0.15 if map_type=='Forest' else 0.05): 
                        # Tree
                        dead = (map_type == 'Graveyard')
                        self.obstacles.append(RenderTree((x*TILE_SIZE + 16, y*TILE_SIZE + 16), dead))
                    elif random.random() < 0.05:
                        # Rock
                        self.obstacles.append(RenderRock((x*TILE_SIZE+10, y*TILE_SIZE+10)))
                    elif random.random() < 0.03:
                        # Log
                        self.obstacles.append(RenderLog((x*TILE_SIZE+10, y*TILE_SIZE+20), random.choice([True, False])))
                    elif random.random() < 0.08: 
                        # Bush
                        self.obstacles.append(RenderBush((x*TILE_SIZE+random.randint(0,32), y*TILE_SIZE+random.randint(0,32))))
                    elif map_type == 'Graveyard' and random.random() < 0.2:
                        # Graves
                        self.obstacles.append(RenderGrave((x*TILE_SIZE+random.randint(5,35), y*TILE_SIZE+random.randint(5,35))))

    def spawn_zombies(self, count):
        for _ in range(count):
            while True:
                x = random.randint(2, MAP_COLS-3) * TILE_SIZE
                y = random.randint(2, MAP_ROWS-3) * TILE_SIZE
                tx, ty = int(x//TILE_SIZE), int(y//TILE_SIZE)
                if self.tiles[ty][tx] in ['path', 'grass', 'dirt', 'road']:
                    if Vector2(x,y).distance_to(self.player.pos) > 500:
                        kind = 0
                        r = random.random()
                        if r < 0.2: kind = 1 
                        elif r < 0.05: kind = 2 
                        self.zombies.append(Zombie((x+32,y+32), kind, self.speech_font, self.sound))
                        break

    def draw_lighting(self):
        dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dark.fill(C_DARKNESS)
        
        def cut_light(pos, radius, strength=255):
            light_surf = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
            pygame.draw.circle(light_surf, (0,0,0,strength), (radius, radius), radius)
            dark.blit(light_surf, (pos.x - radius, pos.y - radius), special_flags=pygame.BLEND_RGBA_SUB)

        p_screen = world_to_screen(self.player.pos, self.camera)
        
        # Player Halo
        cut_light(p_screen, 260, 255)
        
        # Jittery Flashlight Cone
        jitter_angle = random.uniform(-0.02, 0.02)
        beam_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        points = [p_screen]
        beam_len = 460
        beam_width = 0.55
        angle = self.player.angle + jitter_angle
        
        for i in range(12):
            a = angle - beam_width/2 + (beam_width * i / 11)
            end_p = p_screen + Vector2(math.cos(a), math.sin(a)) * beam_len
            points.append(end_p)
            
        pygame.draw.polygon(beam_surf, (255, 255, 255, 45), points)
        dark.blit(beam_surf, (0,0), special_flags=pygame.BLEND_RGBA_SUB)
        
        self.screen.blit(dark, (0,0))
        
        # Vignette Overlay
        self.screen.blit(self.vignette, (0,0), special_flags=pygame.BLEND_RGBA_SUB)

    def draw_menu(self):
        # Dynamic Background
        self.screen.fill((15, 10, 20))
        
        # Update and draw particles (Embers)
        if len(self.menu_particles) < 60:
            self.menu_particles.append({
                'pos': Vector2(random.randint(0, WIDTH), HEIGHT + 10),
                'vel': Vector2(random.uniform(-20, 20), random.uniform(-30, -80)),
                'rad': random.randint(2, 5),
                'color': random.choice([(150, 30, 30), (200, 60, 20), (50, 20, 20)]),
                'life': 255
            })
            
        for p in list(self.menu_particles):
            p['pos'] += p['vel'] * 0.016 
            p['life'] -= 2
            if p['life'] <= 0:
                self.menu_particles.remove(p)
                continue
            
            # Draw glow
            s = pygame.Surface((p['rad']*4, p['rad']*4), pygame.SRCALPHA)
            pygame.draw.circle(s, (*p['color'], int(p['life']*0.5)), (p['rad']*2, p['rad']*2), p['rad']*2)
            self.screen.blit(s, (p['pos'].x - p['rad']*2, p['pos'].y - p['rad']*2), special_flags=pygame.BLEND_ADD)
            pygame.draw.circle(self.screen, (*p['color'], int(p['life'])), (int(p['pos'].x), int(p['pos'].y)), p['rad'])

        # Title
        title_surf = self.big_font.render("ZOMBIE SURVIVAL HD", True, (220, 50, 50))
        shadow_surf = self.big_font.render("ZOMBIE SURVIVAL HD", True, (0, 0, 0))
        self.screen.blit(shadow_surf, (WIDTH//2 - title_surf.get_width()//2 + 4, 84))
        self.screen.blit(title_surf, (WIDTH//2 - title_surf.get_width()//2, 80))
        
        # Subtitle
        sub = self.speech_font.render("NIGHTFALL EDITION", True, (150, 150, 150))
        self.screen.blit(sub, (WIDTH//2 - sub.get_width()//2, 130))

        # Panel Layout
        panel_w, panel_h = 600, 300
        panel_x = WIDTH//2 - panel_w//2
        panel_y = 200
        
        # Draw Glassy Panel
        s = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        s.fill((30, 30, 40, 180))
        pygame.draw.rect(s, (60, 60, 70), (0,0,panel_w,panel_h), 2)
        self.screen.blit(s, (panel_x, panel_y))
        
        y_off = panel_y + 40
        
        # Draw Map Selection
        map_col = (255, 200, 100) if self.menu_row == 0 else (150, 150, 160)
        pygame.draw.rect(self.screen, (0,0,0,100), (panel_x + 50, y_off, panel_w - 100, 50))
        if self.menu_row == 0:
            pygame.draw.rect(self.screen, (200, 50, 50), (panel_x + 50, y_off, panel_w - 100, 50), 2)
            
        lbl = self.font.render("LOCATION", True, (100, 100, 100))
        val = self.font.render(f"< {self.MAP_TYPES[self.selected_map]} >", True, map_col)
        self.screen.blit(lbl, (panel_x + 70, y_off + 15))
        self.screen.blit(val, (panel_x + panel_w - 70 - val.get_width(), y_off + 15))
        
        y_off += 80
        
        # Draw Character Selection
        char_col = (255, 200, 100) if self.menu_row == 1 else (150, 150, 160)
        pygame.draw.rect(self.screen, (0,0,0,100), (panel_x + 50, y_off, panel_w - 100, 50))
        if self.menu_row == 1:
            pygame.draw.rect(self.screen, (200, 50, 50), (panel_x + 50, y_off, panel_w - 100, 50), 2)

        lbl = self.font.render("SURVIVOR", True, (100, 100, 100))
        val = self.font.render(f"< {Player.TYPES[self.selected_char]} >", True, char_col)
        self.screen.blit(lbl, (panel_x + 70, y_off + 15))
        self.screen.blit(val, (panel_x + panel_w - 70 - val.get_width(), y_off + 15))
        
        # Description
        y_off += 70
        desc = ""
        if self.selected_char == 0: desc = "Balanced stats. Standard issue survival gear."
        elif self.selected_char == 1: desc = "High Speed, Low Health. Agile scout."
        elif self.selected_char == 2: desc = "Tanky, Slow. Heavy automatic weapon."
        
        dt_surf = self.speech_font.render(desc, True, (180, 180, 180))
        self.screen.blit(dt_surf, (WIDTH//2 - dt_surf.get_width()//2, y_off))
        
        # Start Prompt
        start_txt = self.font.render("PRESS [SPACE] TO START", True, (255, 255, 255))
        pulse = (math.sin(pygame.time.get_ticks() * 0.005) + 1) * 0.5 * 255
        start_txt.set_alpha(int(pulse))
        self.screen.blit(start_txt, (WIDTH//2 - start_txt.get_width()//2, panel_y + panel_h + 40))

    def run(self):
        running = True
        
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                
                if self.state == 'MENU':
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_SPACE:
                            self.start_game()
                        elif event.key == pygame.K_UP or event.key == pygame.K_DOWN:
                            self.menu_row = 1 - self.menu_row
                        elif event.key == pygame.K_LEFT:
                            if self.menu_row == 0: self.selected_map = (self.selected_map - 1) % len(self.MAP_TYPES)
                            else: self.selected_char = (self.selected_char - 1) % len(Player.TYPES)
                        elif event.key == pygame.K_RIGHT:
                            if self.menu_row == 0: self.selected_map = (self.selected_map + 1) % len(self.MAP_TYPES)
                            else: self.selected_char = (self.selected_char + 1) % len(Player.TYPES)
                            
                elif self.state in ['GAME', 'GAMEOVER', 'VICTORY']:
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_r and (self.game_over or self.victory):
                            self.state = 'MENU' 
                        if event.key == pygame.K_m:
                            self.sound.toggle_music()

                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not (self.game_over or self.victory):
                        if self.player.fire_cd <= 0:
                            self.player.fire_cd = self.player.fire_rate
                            self.player.recoil = 0.15
                            self.screen_shake = 5 if not self.player.crouching else 2
                            self.sound.play('shoot')
                            self.sound.play('shell')
                            
                            mouse = pygame.mouse.get_pos()
                            target = screen_to_world(mouse, self.camera)
                            direction = (target - self.player.pos).normalize()
                            
                            spread = 0.03 if not self.player.crouching else 0.005
                            angle = math.atan2(direction.y, direction.x) + random.uniform(-spread, spread)
                            vel = Vector2(math.cos(angle), math.sin(angle)) * BULLET_SPEED
                            
                            start_pos = self.player.pos + vel.normalize() * 20
                            self.bullets.append(Bullet(start_pos, vel))
                            
                            perp = Vector2(-direction.y, direction.x) * random.choice([-1,1])
                            shell_vel = (perp + direction* -0.5).normalize() * random.uniform(50,150)
                            self.particles.append(ShellCasing(start_pos, shell_vel))

            if self.state == 'MENU':
                self.draw_menu()
                
            elif self.state == 'GAME':
                self.player.update(dt, self.obstacles)
                
                target_cam = self.player.pos
                self.camera += (target_cam - self.camera) * 4 * dt
                
                if self.screen_shake > 0:
                    self.screen_shake = max(0, self.screen_shake - 15 * dt)
                    shake_off = Vector2(random.uniform(-self.screen_shake, self.screen_shake), random.uniform(-self.screen_shake, self.screen_shake))
                    self.camera += shake_off

                # Bullets
                for b in list(self.bullets):
                    hit_wall = b.update(dt, self.obstacles)
                    if hit_wall:
                        self.bullets.remove(b)
                        self.sound.play('hit')
                        for _ in range(5):
                            self.particles.append(Particle(b.pos, Vector2(random.uniform(-50,50), random.uniform(-50,50)), 0.3, (200,200,200), 2))
                    elif not b.alive:
                        if b in self.bullets: self.bullets.remove(b)

                # Zombies
                nearest_z = 9999
                for z in list(self.zombies):
                    z.update(dt, self.player.pos, self.obstacles)
                    d = z.pos.distance_to(self.player.pos)
                    if d < nearest_z: nearest_z = d
                    
                    if d < z.radius + 10:
                        self.player.health -= 0.5
                        self.screen_shake = 2
                        self.sound.play('groan')
                        if random.random() < 0.1:
                            self.particles.append(Particle(self.player.pos, Vector2(random.uniform(-50,50), random.uniform(-50,50)), 1.0, C_BLOOD, 3))
                        
                        # Pain Sound
                        if self.pain_timer <= 0:
                            self.sound.play('scream')
                            self.pain_timer = 1.2 # Cooldown for scream

                    for b in list(self.bullets):
                        if b.pos.distance_to(z.pos) < z.radius + 15:
                            z.health -= 35
                            z.aggro = True
                            b.alive = False
                            if b in self.bullets: self.bullets.remove(b)
                            self.sound.play('hit')
                            
                            for _ in range(6):
                                d = (b.vel.normalize() * -1 + Vector2(random.uniform(-0.5,0.5), random.uniform(-0.5,0.5))).normalize() * 100
                                self.particles.append(Particle(z.pos, d, 0.5, C_BLOOD, 4))
                            
                            if z.health <= 0:
                                self.zombies.remove(z)
                                self.blood_stains.append(BloodStain(z.pos, 30))
                                for _ in range(15):
                                     self.particles.append(Particle(z.pos, Vector2(random.uniform(-150,150), random.uniform(-150,150)), 1.0, C_BLOOD, 5))
                                break
                
                # Timers
                self.prox_timer -= dt
                if nearest_z < 200 and self.prox_timer <= 0:
                    self.sound.play('breath')
                    self.prox_timer = 2.0 + random.random()
                
                if self.pain_timer > 0:
                    self.pain_timer -= dt

                for p in list(self.particles):
                    p.update(dt)
                    if p.life <= 0: self.particles.remove(p)
                
                for bs in list(self.blood_stains):
                    bs.life -= dt
                    if bs.life <= 0: self.blood_stains.remove(bs)

                if len(self.zombies) == 0:
                    self.wave_timer -= dt
                    if self.wave_timer <= 0:
                        if self.wave >= MAX_WAVES:
                            self.victory = True
                            self.state = 'VICTORY'
                        else:
                            self.wave += 1
                            self.spawn_zombies(4 + self.wave * 2)
                            self.wave_timer = 5.0
                            self.sound.play('groan')
                
                if self.player.health <= 0:
                    self.game_over = True
                    self.state = 'GAMEOVER'

                # === Draw ===
                self.screen.fill(C_BG)
                
                cam_x = int(self.camera.x / TILE_SIZE)
                cam_y = int(self.camera.y / TILE_SIZE)
                view_w = WIDTH // TILE_SIZE + 2
                view_h = HEIGHT // TILE_SIZE + 2
                
                # 1. Floor
                for y in range(max(0, cam_y - view_h//2), min(MAP_ROWS, cam_y + view_h//2 + 1)):
                    for x in range(max(0, cam_x - view_w//2), min(MAP_COLS, cam_x + view_w//2 + 1)):
                        t = self.tiles[y][x]
                        pos = (x*TILE_SIZE - int(self.camera.x - WIDTH/2), 
                               y*TILE_SIZE - int(self.camera.y - HEIGHT/2))
                        
                        if t == 'grass': self.screen.blit(self.grass_tex, pos)
                        elif t == 'dirt': self.screen.blit(self.dirt_tex, pos)
                        elif t == 'path': self.screen.blit(self.path_tex, pos)
                        elif t == 'road': self.screen.blit(self.road_tex, pos)
                        elif t == 'water': pygame.draw.rect(self.screen, C_WATER, (*pos, TILE_SIZE, TILE_SIZE))
                        elif t == 'wall': pygame.draw.rect(self.screen, (20,20,20), (*pos, TILE_SIZE, TILE_SIZE))

                for bs in self.blood_stains:
                    bs.draw(self.screen, self.camera)

                # 2. Objects (Depth Sort)
                render_list = []
                render_list.append(self.player)
                for z in self.zombies: render_list.append(z)
                
                # Map Obstacles
                for obj in self.obstacles:
                    # Cull
                    dx = abs(obj.pos.x - self.camera.x)
                    dy = abs(obj.pos.y - self.camera.y)
                    if dx < WIDTH/2 + 100 and dy < HEIGHT/2 + 100:
                        render_list.append(obj)
                
                # Add particles to sort? No, usually particles on top, but shell casings on floor
                for p in self.particles:
                    if isinstance(p, ShellCasing): render_list.append(p)

                render_list.sort(key=lambda o: o.pos.y if hasattr(o, 'pos') and not hasattr(o, 'y_sort') else o.y_sort)
                
                for obj in render_list:
                    obj.draw(self.screen, self.camera)

                # Particles (Airborne)
                for p in self.particles: 
                    if not isinstance(p, ShellCasing): p.draw(self.screen, self.camera)
                for b in self.bullets: b.draw(self.screen, self.camera)

                # Lighting & UI
                self.draw_lighting()

                score_txt = self.font.render(f"WAVE {self.wave}/{MAX_WAVES} | ZOMBIES: {len(self.zombies)}", True, (255, 255, 255))
                self.screen.blit(score_txt, (20, 20))
                
                pygame.draw.rect(self.screen, (50,0,0), (20, HEIGHT-40, 200, 20))
                pygame.draw.rect(self.screen, (200,0,0), (20, HEIGHT-40, 200 * (max(0, self.player.health)/self.player.max_health), 20))
                pygame.draw.rect(self.screen, (255,255,255), (20, HEIGHT-40, 200, 20), 2)

            elif self.state == 'GAMEOVER':
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((50, 0, 0, 150))
                self.screen.blit(overlay, (0,0))
                t = self.big_font.render("YOU DIED", True, (255, 50, 50))
                t2 = self.font.render("Press R to Return to Menu", True, (200, 200, 200))
                self.screen.blit(t, (WIDTH/2 - t.get_width()/2, HEIGHT/2 - 50))
                self.screen.blit(t2, (WIDTH/2 - t2.get_width()/2, HEIGHT/2 + 20))
            
            elif self.state == 'VICTORY':
                overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                overlay.fill((0, 50, 0, 150))
                self.screen.blit(overlay, (0,0))
                t = self.big_font.render("VICTORY!", True, (100, 255, 100))
                t2 = self.font.render("You Survived the Horde", True, (200, 255, 200))
                t3 = self.font.render("Press R to Return to Menu", True, (200, 200, 200))
                self.screen.blit(t, (WIDTH/2 - t.get_width()/2, HEIGHT/2 - 60))
                self.screen.blit(t2, (WIDTH/2 - t2.get_width()/2, HEIGHT/2))
                self.screen.blit(t3, (WIDTH/2 - t3.get_width()/2, HEIGHT/2 + 40))

            pygame.display.flip()

if __name__ == "__main__":
    Game().run()
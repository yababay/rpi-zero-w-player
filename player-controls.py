#!/usr/bin/env python3
import os
import subprocess
from gpiozero import Button
from signal import pause

# Глобальные переменные для управления плейлистами и звуком
current_playlist_idx = 1  # Начинаем с 1-го плейлиста
saved_volume = 100        # Память для функции Mute
volume_direction = -1     # Направление изменения: -1 (тише), +1 (громче)

# === КЛАВИАТУРА 1: УПРАВЛЕНИЕ ТРЕКАМИ (Внешний ряд пинов) ===
btn_prev_track = Button(21, pull_up=True, bounce_time=0.05)
btn_play_pause = Button(20, pull_up=True, bounce_time=0.05)
btn_next_track = Button(16, pull_up=True, bounce_time=0.05)

# === КЛАВИАТУРА 2: УПРАВЛЕНИЕ ПЛЕЙЛИСТАМИ И ЗВУКОМ (Внутренний ряд) ===
btn_prev_playlist = Button(26, pull_up=True, bounce_time=0.05)
btn_next_playlist = Button(19, pull_up=True, bounce_time=0.05)
# Свободная кнопка на GPIO 13 для функции Mute
btn_mute          = Button(13, pull_up=True, bounce_time=0.05)

# --- Функции клавиатуры 1 (Треки) ---
def track_prev():
    print("Кнопка: Назад")
    subprocess.run(["mpc", "prev"])

def track_play():
    print("Кнопка: Плей/Пауза")
    subprocess.run(["mpc", "toggle"])

def track_next():
    print("Кнопка: Вперед")
    subprocess.run(["mpc", "next"])


# --- Функции клавиатуры 2 (Плейлисты) ---
def playlist_next():
    global current_playlist_idx
    current_playlist_idx += 1
    print(f"Кнопка: Следующий плейлист (Номер {current_playlist_idx})")
    
    try:
        # 1. Получаем список всех плейлистов через mpc lsplaylists
        res = subprocess.run(["mpc", "lsplaylists"], capture_output=True, text=True, check=True)
        playlists = res.stdout.splitlines()
        
        # Проверяем, не вышли ли мы за верхнюю границу общего списка
        if current_playlist_idx > len(playlists):
            print(f"Внимание: Плейлист №{current_playlist_idx} не существует. Возврат к началу.")
            current_playlist_idx = 1
            
        # Забираем нужное имя (индекс в Python начинается с 0, поэтому вычитаем 1)
        target_playlist = playlists[current_playlist_idx - 1]
        print(f"Загрузка плейлиста: {target_playlist}")
        
        # 2. Безопасно очищаем очередь, загружаем и запускаем плеер без использования Shell
        subprocess.run(["mpc", "clear"], check=True)
        subprocess.run(["mpc", "load", target_playlist], check=True)
        subprocess.run(["mpc", "play"], check=True)
        
    except Exception as e:
        print(f"Ошибка при смене плейлиста: {e}")

def playlist_prev():
    global current_playlist_idx
    # ЗАЩИТА: Блокировка для первого плейлиста
    if current_playlist_idx <= 1:
        print("Внимание: Вы на первом плейлисте, переключение назад заблокировано.")
        return
        
    current_playlist_idx -= 1
    print(f"Кнопка: Предыдущий плейлист (Номер {current_playlist_idx})")
    
    try:
        res = subprocess.run(["mpc", "lsplaylists"], capture_output=True, text=True, check=True)
        playlists = res.stdout.splitlines()
        
        target_playlist = playlists[current_playlist_idx - 1]
        print(f"Загрузка плейлиста: {target_playlist}")
        
        subprocess.run(["mpc", "clear"], check=True)
        subprocess.run(["mpc", "load", target_playlist], check=True)
        subprocess.run(["mpc", "play"], check=True)
        
    except Exception as e:
        print(f"Ошибка при смене плейлиста: {e}")
      
# --- Функция циклической регулировки громкости на одной кнопке ---
def toggle_mute():
    global volume_direction
    try:
        # 1. Получаем текущую громкость из вывода mpc (строка вида "volume: 80%")
        result = subprocess.run(["mpc", "volume"], capture_output=True, text=True, check=True)
        current_vol_str = result.stdout.strip()
        
        # Вырезаем только цифры из строки
        vol_digits = "".join(filter(str.isdigit, current_vol_str))
        current_volume = int(vol_digits) if vol_digits else 100
        
        # 2. Определяем направление шага
        if current_volume >= 100:
            volume_direction = -1  # Достигли максимума, теперь идем вниз
            print("Достигнут максимум громкости (100%). Переключаем направление вниз.")
        elif current_volume <= 0:
            volume_direction = 1   # Достигли минимума, теперь идем вверх
            print("Достигнут минимум громкости (0%). Переключаем направление вверх.")
            
        # 3. Рассчитываем новую громкость с шагом 10
        new_volume = current_volume + (volume_direction * 10)
        
        # Страховка границ (на всякий случай)
        if new_volume > 100: new_volume = 100
        if new_volume < 0: new_volume = 0
        
        # 4. Применяем новую громкость в mpc
        print(f"Кнопка громкости: изменяем {current_volume}% -> {new_volume}%")
        subprocess.run(["mpc", "volume", str(new_volume)], check=True)
        
    except Exception as e:
        print(f"Ошибка при регулировке громкости: {e}")

# === ПРИВЯЗКА ФУНКЦИЙ К ЖЕЛЕЗНЫМ ПИНАМ ===
btn_prev_track.when_pressed = track_prev
btn_play_pause.when_pressed = track_play
btn_next_track.when_pressed = track_next

btn_prev_playlist.when_pressed = playlist_prev
btn_next_playlist.when_pressed = playlist_next
btn_mute.when_pressed = toggle_mute

print("Обновленная система кнопок с защитой плейлистов и функцией Mute запущена...")
pause()

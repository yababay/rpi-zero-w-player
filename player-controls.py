#!/usr/bin/env python3
import os
import subprocess
from gpiozero import Button
from signal import pause

# Глобальные переменные для управления плейлистами и звуком
current_playlist_idx = 1  # Начинаем с 1-го плейлиста
saved_volume = 100        # Память для функции Mute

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
      
# --- Функция Mute (Глушение звука) ---
def toggle_mute():
    global saved_volume
    try:
        # Узнаем текущую громкость из вывода mpc (строка вида "volume: 80%")
        result = subprocess.run(["mpc", "volume"], capture_output=True, text=True)
        current_vol_str = result.stdout.strip()
        
        if "volume:  0%" in current_vol_str or "volume:0%" in current_vol_str.replace(" ", ""):
            # Если звук уже на нуле, возвращаем сохраненное значение
            print(f"Кнопка Mute: Включаем звук обратно на {saved_volume}%")
            subprocess.run(["mpc", "volume", str(saved_volume)])
        else:
            # Запоминаем текущую громкость (вырезаем цифры)
            vol_digits = "".join(filter(str.isdigit, current_vol_str))
            saved_volume = int(vol_digits) if vol_digits else 100
            if saved_volume == 0: saved_volume = 100 # Страховка
            
            print(f"Кнопка Mute: Глушим звук (сохранено значение {saved_volume}%)")
            subprocess.run(["mpc", "volume", "0"])
    except Exception as e:
        print(f"Ошибка при обработке Mute: {e}")


# === ПРИВЯЗКА ФУНКЦИЙ К ЖЕЛЕЗНЫМ ПИНАМ ===
btn_prev_track.when_pressed = track_prev
btn_play_pause.when_pressed = track_play
btn_next_track.when_pressed = track_next

btn_prev_playlist.when_pressed = playlist_prev
btn_next_playlist.when_pressed = playlist_next
btn_mute.when_pressed = toggle_mute

print("Обновленная система кнопок с защитой плейлистов и функцией Mute запущена...")
pause()

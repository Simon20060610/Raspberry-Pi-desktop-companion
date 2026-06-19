import pygame


_mixer_ready = False


def init_audio():
    global _mixer_ready
    if not _mixer_ready:
        pygame.mixer.init(frequency=32000, size=-16, channels=2, buffer=4096)
        _mixer_ready = True


def play_audio(file_path):
    init_audio()
    pygame.mixer.music.load(file_path)
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        pygame.time.Clock().tick(10)
    pygame.mixer.music.unload()

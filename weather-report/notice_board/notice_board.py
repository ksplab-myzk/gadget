import json
import os
import re
import sys

import pygame

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from common.utils import log, safe_save


CARD_W = 1080
CARD_H = 480
CONFIG_PATH = os.path.join(PROJECT_ROOT, "notice_board", "config.json")
FONT_PATH = os.path.join(PROJECT_ROOT, "fonts", "HGHakushuPengyososhotai.ttc")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as config_file:
        config = json.load(config_file)

    if not isinstance(config, dict):
        raise ValueError("config.json must contain a JSON object")
    if not isinstance(config.get("title"), str) or not config["title"].strip():
        raise ValueError("config.json must contain a non-empty title")
    if not isinstance(config.get("content"), str) or not config["content"].strip():
        raise ValueError("config.json must contain non-empty Markdown content")
    if not isinstance(config.get("posted_at", ""), str):
        raise ValueError("posted_at must be a string")

    for path_key in ("output_path", "temp_path"):
        path = config.get(path_key)
        if not isinstance(path, str) or not path.strip():
            raise ValueError(f"config.json must contain a non-empty {path_key}")
        config[path_key] = os.path.join(PROJECT_ROOT, path)
    return config


def _plain_markdown(text):
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(`{1,3})(.*?)\1", r"\2", text)
    text = re.sub(r"(\*\*|__|~~|\*|_)(.*?)\1", r"\2", text)
    return text


def _wrap_text(text, font, max_width):
    if not text:
        return [""]

    wrapped = []
    line = ""
    for character in text:
        candidate = line + character
        if line and font.size(candidate)[0] > max_width:
            wrapped.append(line.rstrip())
            line = character.lstrip()
        else:
            line = candidate
    if line:
        wrapped.append(line.rstrip())
    return wrapped


def _markdown_lines(content):
    body_font = pygame.font.Font(FONT_PATH, 52)
    heading_fonts = {
        1: pygame.font.Font(FONT_PATH, 58),
        2: pygame.font.Font(FONT_PATH, 50),
        3: pygame.font.Font(FONT_PATH, 44),
    }
    rendered_lines = []

    for source_line in content.splitlines():
        if not source_line.strip():
            rendered_lines.append((None, "", 10))
            continue

        heading = re.match(r"^\s{0,3}(#{1,3})\s+(.+?)\s*#*\s*$", source_line)
        if heading:
            level = len(heading.group(1))
            rendered_lines.extend(
                (heading_fonts[level], line, 5)
                for line in _wrap_text(_plain_markdown(heading.group(2)), heading_fonts[level], 960)
            )
            continue

        list_item = re.match(r"^\s*[-+*]\s+(.+)$", source_line)
        numbered_item = re.match(r"^\s*(\d+)\.\s+(.+)$", source_line)
        quote = re.match(r"^\s*>\s?(.*)$", source_line)
        if list_item:
            text = "• " + _plain_markdown(list_item.group(1))
            indent = 24
        elif numbered_item:
            text = numbered_item.group(1) + ". " + _plain_markdown(numbered_item.group(2))
            indent = 24
        elif quote:
            text = "│ " + _plain_markdown(quote.group(1))
            indent = 24
        else:
            text = _plain_markdown(source_line.strip())
            indent = 0

        rendered_lines.extend(
            (body_font, line, 2)
            for line in _wrap_text(text, body_font, 960 - indent)
        )

    return rendered_lines


def draw_card(config, dark_mode=False):
    pygame.init()
    card = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)

    if dark_mode:
        frame_colors = ((68, 43, 27), (105, 69, 38), (139, 96, 52))
        corner_colors = ((48, 31, 21), (205, 171, 112))
        paper_shadow_color = (18, 38, 31)
        paper_color = (30, 79, 61)
        title_color = (238, 241, 224)
        meta_color = (198, 210, 188)
        divider_color = (177, 198, 177)
        content_color = (231, 237, 223)
    else:
        frame_colors = ((128, 137, 140), (205, 211, 212), (238, 240, 238))
        corner_colors = ((92, 102, 105), (248, 249, 247))
        paper_shadow_color = (178, 184, 183)
        paper_color = (250, 251, 248)
        title_color = (39, 68, 92)
        meta_color = (99, 112, 119)
        divider_color = (190, 198, 199)
        content_color = (48, 73, 91)

    pygame.draw.rect(card, frame_colors[0], (0, 0, CARD_W, CARD_H), border_radius=24)
    pygame.draw.rect(card, frame_colors[1], (6, 6, CARD_W - 12, CARD_H - 12), border_radius=18)
    pygame.draw.rect(card, frame_colors[2], (12, 12, CARD_W - 24, CARD_H - 24), border_radius=14)

    if dark_mode:
        for y in range(18, CARD_H - 18, 10):
            offset = (y // 10) % 3
            pygame.draw.line(card, (119, 77, 43), (14, y + offset), (CARD_W - 14, y - offset), 1)
        for x in range(35, CARD_W - 35, 170):
            for y in range(15, CARD_H - 15, 43):
                pygame.draw.line(card, (91, 58, 34), (x, y), (x + 38, y + 7), 1)
    else:
        pygame.draw.line(card, (255, 255, 255), (24, 16), (CARD_W - 24, 16), 2)
        pygame.draw.line(card, (112, 121, 124), (24, CARD_H - 17), (CARD_W - 24, CARD_H - 17), 3)

    for x in (24, CARD_W - 24):
        for y in (24, CARD_H - 24):
            pygame.draw.circle(card, corner_colors[0], (x, y), 7)
            pygame.draw.circle(card, corner_colors[1], (x - 2, y - 2), 2)

    paper_rect = pygame.Rect(24, 24, CARD_W - 48, CARD_H - 48)
    pygame.draw.rect(card, paper_shadow_color, paper_rect.move(3, 5), border_radius=12)
    pygame.draw.rect(card, paper_color, paper_rect, border_radius=12)

    if dark_mode:
        for x in range(36, CARD_W - 36, 19):
            shade = 31 + (x % 5)
            pygame.draw.line(card, (shade, 84, 66), (x, 28), (x + 3, CARD_H - 28), 1)
        for y in range(32, CARD_H - 32, 23):
            pygame.draw.line(card, (38, 86, 68), (30, y), (CARD_W - 30, y + 2), 1)
    else:
        pygame.draw.line(card, (245, 247, 245), (28, CARD_H - 25), (CARD_W - 28, CARD_H - 25), 2)

    title_font = pygame.font.Font(FONT_PATH, 68)
    meta_font = pygame.font.Font(FONT_PATH, 36)

    title = config["title"].strip()
    title_lines = _wrap_text(title, title_font, 820)
    title_y = 42
    for line in title_lines[:2]:
        card.blit(title_font.render(line, True, title_color), (52, title_y))
        title_y += title_font.get_linesize() + 2

    posted_at = config.get("posted_at", "").strip()
    if posted_at:
        posted_surface = meta_font.render(posted_at, True, meta_color)
        card.blit(posted_surface, (CARD_W - 52 - posted_surface.get_width(), 42))

    divider_y = max(132, title_y + 4)
    pygame.draw.line(card, divider_color, (52, divider_y), (CARD_W - 52, divider_y), 2)

    content_top = divider_y + 15
    content_bottom = CARD_H - 62
    previous_clip = card.get_clip()
    card.set_clip(pygame.Rect(52, content_top, CARD_W - 104, content_bottom - content_top))
    y = content_top
    content_lines = _markdown_lines(config["content"])
    for index, (font, line, gap) in enumerate(content_lines):
        if font is None:
            y += gap
            continue
        line_height = max(font.get_linesize(), 24)
        if y + line_height > content_bottom:
            if index < len(content_lines):
                omission = meta_font.render("…", True, meta_color)
                card.blit(omission, (CARD_W - 76, content_bottom - omission.get_height()))
            break
        card.blit(font.render(line, True, content_color), (60, y))
        y += line_height + gap
    card.set_clip(previous_clip)
    return card


def main():
    try:
        config = load_config()
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as error:
        log("notice_board", f"ERROR: Invalid configuration: {error}")
        return False

    try:
        card = draw_card(config)
        dark_card = draw_card(config, dark_mode=True)
        light_output_path = os.path.splitext(config["output_path"])[0] + "_light.png"
        light_temp_path = os.path.splitext(config["temp_path"])[0] + "_light.png"
        dark_saved = safe_save(dark_card, config["temp_path"], config["output_path"])
        light_saved = safe_save(card, light_temp_path, light_output_path)
        saved = dark_saved and light_saved
    finally:
        pygame.quit()

    log(
        "notice_board",
        "OK: Updated light and dark images"
        if saved
        else "WARN: One or more image saves failed; previous outputs were retained",
    )
    return saved


if __name__ == "__main__":
    main()

# Stardew Valley — офлайн-гайд (данные)

Выгрузка русской Stardew Valley Wiki для будущего офлайн-приложения.

> Текст вики — под лицензией **CC BY-NC-SA 3.0**, изображения принадлежат
> **ConcernedApe**. Подробности в `ATTRIBUTION.md`.

## Живая версия

Онлайн-предпросмотр: **https://zpvlc.github.io/stardew-guide/**

Публикуется автоматически из папки `preview/` при пуше в `main`
(GitHub Actions, `.github/workflows/pages.yml`). Перед публикацией симлинк
`preview/images → ../data/images` разворачивается в настоящие файлы.

## Структура

```
stardew-wiki/
├── wiki_api.py          общий клиент MediaWiki API (через curl)
├── download_wiki.py     этап 1: викитекст всех статей  -> data/pages.jsonl
├── download_html.py     этап 2: отрендеренный HTML      -> data/html/*.html
├── download_images.py   этап 3: картинки                -> data/images/*
├── build_content.py     этап 4: сборка офлайн-превью    -> preview/*
├── build_calendar.py    календарь: события, д.р., культуры -> data/calendar.json
├── build_calendar_page.py  интерактивная страница календаря -> preview/calendar.html
├── ATTRIBUTION.md       лицензия и атрибуция
├── build_bundles.py     парсер узелков                  -> data/bundles.json
├── preview/             статичный предпросмотр (Material Design 3)
│   ├── index.html       главная: календарь + поиск + узелки
│   ├── calendar.html    то же (алиас главной)
│   ├── all.html         список всех страниц
│   ├── pages/           статьи
│   ├── style.css        тема Material Design 3 (тёмная)
│   ├── ui.js            ripple-эффект
│   └── fonts/           Roboto (локально, офлайн)
└── data/
    ├── siteinfo.json    сведения о вики
    ├── index.json       индекс заголовков (для поиска)
    ├── pages.jsonl      викитекст всех страниц
    ├── redirects.json    редирект -> целевая страница
    ├── html/<id>.html    сырой HTML отрендеренной статьи
    ├── html_meta.jsonl   метаданные HTML (pageid, title, revid)
    ├── images/           скачанные изображения
    ├── images_map.json   оригинальный URL -> локальный файл
    └── calendar.json     календарь: праздники, дни рождения, события, культуры
```

## Запуск этапов

```bash
python3 download_wiki.py         # ns=0, статьи
python3 download_html.py         # ~2000 запросов
python3 download_images.py       # ~4500 картинок
python3 build_content.py         # предпросмотр
```

Все скрипты докачиваемые: повторный запуск пропускает уже готовое.

## Требования к приложению (черновик)

- **Android:** Kotlin + Jetpack Compose (Material You).
- **iOS:** Swift + UIKit (для iOS 12), сборка через Theos на Linux.
- Контент и картинки встраиваются в бандл; поиск — локальный индекс.

from pathlib import Path
p=Path('save_editor/editor.py');s=p.read_text('utf-8-sig')
a=s.index('from friendly import FriendlyMixin');b=s.index('def validate_schema(',a)
s=s[:a]+s[b:]
a=s.index('    else:\n        import tkinter as tk',s.index('def main():'));b=s.index("\n\nif __name__",a)
s=s[:a]+"    else:\n        from qt_editor import main as qt_main\n        qt_main()\n"+s[b:]
p.write_text(s,'utf-8')
translations={
'GTA VI  •  ЛОКАЛЬНЫЙ РЕДАКТОР СОХРАНЕНИЙ':'GTA VI  •  OFFLINE SAVE EDITOR',
'Откройте слот. Перед записью закройте игру и эмулятор.':'Open a slot. Close the game and runtime before saving.',
'Персонажи и деньги':'Characters & money',
'Поиск: здоровье, броня, инвентари, хеш или значение':'Search: health, armour, inventory, hash or value',
'Выделите поле для пояснения. Двойной щелчок — изменить.':'Select a field for help. Double-click a value to edit it.',
'Работа локальная • Автобэкап перед записью':'Offline editing • Automatic backups before saving',
'Отбросить несохранённые изменения?':'Discard unapplied changes to the document?',
'Операция отменена; исходные файлы сохранены':'Operation cancelled; original files preserved',
'Обработка и проверка…':'Processing and verifying…',
'Папка с контейнерами SARC…':'Folder containing SARC containers',
'Есть несохранённые правки':'Unsaved changes',
'Проверка целостности пройдена':'Integrity checks passed',
'Перед записью закройте игру • Изменения применяются только кнопкой «Сохранить в игру»':'Close the game before saving • Only Save to game writes files',
'ВАША ИСТОРИЯ. ВАШИ ПРАВИЛА.\n\nВыберите слот сверху и нажмите «Открыть».':'YOUR STORY. YOUR RULES.\n\nSelect a slot above and click Open.',
'Профиль и настройки доступны в детальном режиме → «Все данные».':'Profile and settings are available in Detailed mode → All data.',
'Структура этого слота не распознана: ':'Unrecognized slot structure: ',
'Длина шкалы. При применении синхронизируются характеристики и статистика. Текущее значение: ':'Bar capacity. Apply synchronizes attributes and statistics. Current value: ',
'Длина шкал, а не текущее заполнение. • означает расхождение копий: применение синхронизирует их. Спецспособность не снимает сюжетные запреты.':'Bar capacity, not current fill. • marks conflicting copies; Apply synchronizes them. Focus capacity does not bypass story restrictions.',
'Все шкалы → 100':'All capacities → 100',
'Применить жизненные показатели':'Apply capacities',
'Шкалы недоступны: ':'Capacities unavailable: ',
'Предел этого счёта: $ ':'Account limit: $ ',
'Пределы берутся из слота. Банк, инвентарь, журнал и статистика обновляются совместно. Отсутствующие кошельки не создаются.':'Limits come from this save. Inventory, bank ledger and statistics are updated together. Missing wallets are not created.',
'Применить суммы':'Apply money',
'Закройте игру и эмулятор.\nЗаписать применённые правки с ZIP-бэкапом?\n\nЗначения в формах сначала нужно применить соответствующей кнопкой.':'Close the game and runtime.\nWrite applied changes and create a ZIP backup?\n\nUse the Apply buttons first; un-applied form values are not saved.',
'Бэкап повреждён или относится к другому слоту.':'The backup is damaged or belongs to a different slot.',
'Дождитесь завершения операции.':'Please wait for the current operation to finish.',
'Сохранено. Бэкап: ':'Saved. Backup: ',
'Неофициальный локальный редактор.\nQt / PySide6. Палитра вдохновлена GTA VI.\nКодек: alfizari/GTA-6-Save-decrypt.\nМодули шкал, денег и статистики: Save Garage, Copyright © 2026 NotHGM и CoreyLyu76, GPL v3 + NOTICE.\nИсходники и лицензии: save_editor/reference.\nАдаптация интерфейса и stat helpers: 14.12.2026.\nРаспространение GPL-компонентов допускается по их лицензии. Гарантия отсутствует.': 'Unofficial offline editor. Qt / PySide6. GTA VI inspired palette.\n\nBased on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)\nThis is a modified version of Save Garage, not the official one. NotHGM does not make, check or support this version.\nCopyright (C) 2026 NotHGM and CoreyLyu76. GPL v3 + NOTICE.\nSource and license: save_editor/reference. No warranty.\nCodec: alfizari/GTA-6-Save-decrypt, separately downloaded dependency.',
'Компактный':'Compact','Детальный':'Detailed','О программе / лицензии':'About / licenses',
'Операция отменена':'Operation cancelled','Откройте слот.':'Open a slot.',
'Открыть':'Open','Папка…':'Folder…','Найти':'Search','Все поля':'All fields',
'Параметр':'Field','Значение':'Value','Тип':'Type','Экспорт JSON':'Export JSON',
'Импорт JSON':'Import JSON','Восстановить ZIP':'Restore ZIP','Восстановить бэкап':'Restore backup',
'Все данные':'All data','Отменить правку':'Undo','Сохранить в игру':'Save to game',
'ЛЮСИЯ':'LUCIA','ДЖЕЙСОН':'JASON','ДЕНЬГИ':'MONEY','Наличные — ':'Cash — ',
'Люсия':'Lucia','Джейсон':'Jason','Банк BuckMe':'BuckMe checking','Семейные накопления':'Family savings',
' элементов':' items','Значение JSON:':'JSON value:','Найдено: ':'Found: ','Показано: ':'Shown: ','Обработка':'Processing',
'Счёт недоступен для обычной правки.':'This account is not available for standard editing.',
'Сумма превышает предел счёта.':'Amount exceeds this account limit.',
'Деньги не прошли повторную проверку.':'Money failed verification.',
'Здоровье':'Health','Выносливость в бою':'Melee stamina','Выносливость':'Stamina','Спецспособность':'Focus',
'Недопустимое число: ':'Invalid number: ',
'Неподдерживаемая версия или неверная контрольная сумма ASAV.':'Unsupported version or invalid ASAV header checksum.',
'Сохранение не прошло проверку целостности.':'Save failed integrity checks.',
'Неверный размер несжатого контейнера.':'Invalid uncompressed container size.',
'Этот режим ASAV не поддерживается.':'Unsupported ASAV storage mode.',
'Тип документа изменился.':'Document type has changed.',
'Нельзя удалять или добавлять корневые блоки.':'Root blocks cannot be added or removed.',
'Результат не прошёл повторную проверку ASAV.':'Output failed ASAV verification.',
'Профиль должен содержать только RawProfileHex.':'Profile must contain only RawProfileHex.',
'Размер бинарного профиля менять нельзя.':'Binary profile length cannot be changed.',
'Данные изменились при повторном чтении. Запись отменена.':'Read-back verification failed. Write cancelled.',
'Сохраните тип значения: ':'Keep the original value type: ',
'Число должно быть конечным.':'The number must be finite.',
'Файлы 0 и 1 не согласованы. Закройте игру и повторите.':'Files 0 and 1 do not match. Close the game and retry.',
'Игра или другая программа изменила слот. Откройте его заново.':'The game or another program changed this slot. Reopen it.',
'Слот изменился во время подготовки. Запись отменена.':'Slot changed during preparation. Write cancelled.',
'Состав полей JSON изменён.':'JSON field structure has changed.',
'Размер массива JSON изменён.':'JSON array length has changed.',
}
for name in ['qt_editor.py','editor.py','features.py']:
 p=Path('save_editor')/name;s=p.read_text('utf-8-sig')
 for a,b in sorted(translations.items(),key=lambda x:len(x[0]),reverse=True):
  # Python source literals contain escaped newlines.
  s=s.replace(a.replace('\n',r'\n'),b.replace('\n',r'\n'))
 p.write_text(s,'utf-8')

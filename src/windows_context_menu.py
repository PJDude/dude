import subprocess
import sys
from pathlib import Path
from os.path import normcase, normpath


_MENU_ENTRIES = (
    (r'Software\Classes\Directory\shell\PJDude.DudeScan', (r'%1\.', '%*'), 'Player'),
    (r'Software\Classes\Drive\shell\PJDude.DudeScan', (r'%1\.', '%*'), 'Player'),
    (r'Software\Classes\Directory\Background\shell\PJDude.DudeScan', (r'%V\.',), None),
)
_MENU_LABEL = 'Scan with DUDE'


def _get_winreg():
    try:
        import winreg
    except ImportError as error:
        raise OSError('Windows Explorer context menus are only available on Windows.') from error
    return winreg


def _command_prefix(executable_file, script_file, is_frozen):
    if is_frozen:
        return [str(Path(executable_file).resolve())]

    interpreter = Path(sys.executable)
    windowless_interpreter = interpreter.with_name('pythonw.exe')
    if windowless_interpreter.is_file():
        interpreter = windowless_interpreter

    return [str(interpreter.resolve()), str(Path(script_file).resolve())]


def normalize_context_paths(paths):
    unique_paths = []
    seen_paths = set()
    for path in paths:
        if path in ('%*', '%V'):
            continue
        path_key = normcase(normpath(path))
        if path_key not in seen_paths:
            seen_paths.add(path_key)
            unique_paths.append(path)
    return unique_paths


def register(executable_file, script_file, is_frozen):
    winreg = _get_winreg()
    command_prefix = _command_prefix(executable_file, script_file, is_frozen)

    for menu_path, path_placeholders, multi_select_model in _MENU_ENTRIES:
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            menu_path,
            0,
            winreg.KEY_WRITE,
        ) as menu_key:
            winreg.SetValueEx(
                menu_key,
                'MUIVerb',
                0,
                winreg.REG_SZ,
                _MENU_LABEL,
            )
            if multi_select_model:
                # Player tells Explorer to pass all selected folders in one invocation.
                winreg.SetValueEx(
                    menu_key,
                    'MultiSelectModel',
                    0,
                    winreg.REG_SZ,
                    multi_select_model,
                )

        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            menu_path + r'\command',
            0,
            winreg.KEY_WRITE,
        ) as command_key:
            command = subprocess.list2cmdline(command_prefix)
            path_arguments = ' '.join(
                placeholder if placeholder == '%*' else f'"{placeholder}"'
                for placeholder in path_placeholders
            )
            winreg.SetValueEx(
                command_key,
                None,
                0,
                winreg.REG_SZ,
                f'{command} --windows-context-menu {path_arguments}',
            )


def unregister():
    winreg = _get_winreg()
    for menu_path, _, _ in _MENU_ENTRIES:
        try:
            winreg.DeleteKey(
                winreg.HKEY_CURRENT_USER,
                menu_path + r'\command',
            )
        except FileNotFoundError:
            pass

        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, menu_path)
        except FileNotFoundError:
            pass

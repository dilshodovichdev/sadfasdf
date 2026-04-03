# screw cloner mobile - discord server cloner for android
# version: 2.0 mobile
# features: license system, token persistence, server cloning
# =============================================================================

import json
import os
import time
import random
import re
import base64
import hashlib
import secrets
from datetime import datetime, timedelta
import requests

# kivy imports
from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.checkbox import CheckBox
from kivy.properties import StringProperty, ListProperty
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.utils import platform

# android storage path
if platform == 'android':
    from android.storage import app_storage_path
    from jnius import autoclass
    storage_dir = app_storage_path()
else:
    storage_dir = os.path.dirname(os.path.abspath(__file__))

# config files
license_file = os.path.join(storage_dir, 'screw_licenses.json')
token_file = os.path.join(storage_dir, 'screw_token.dat')

# admin config
admin_username = "mriloveall"
admin_user_id = "1469042239392055602"

# =============================================================================
# license system
# =============================================================================

def generate_license_key():
    parts = [''.join(secrets.choice('ABCDEF0123456789') for _ in range(4)) for _ in range(4)]
    return '-'.join(parts)

def hash_key(key):
    return hashlib.sha256(key.encode()).hexdigest()

def load_licenses():
    try:
        if not os.path.exists(license_file):
            return {}
        with open(license_file, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_licenses(licenses):
    with open(license_file, 'w') as f:
        json.dump(licenses, f, indent=2)

def validate_license(key):
    key_hash = hash_key(key)
    licenses = load_licenses()
    if key_hash in licenses:
        license_data = licenses[key_hash]
        if not license_data.get('used', False):
            if license_data.get('expires_at'):
                expires = datetime.fromisoformat(license_data['expires_at'])
                if datetime.now() > expires:
                    return False, "license expired"
            return True, license_data
        return False, "license already used"
    return False, "invalid license key"

def activate_license(key, username, user_id):
    licenses = load_licenses()
    key_hash = hash_key(key)
    if key_hash in licenses:
        licenses[key_hash]['used'] = True
        licenses[key_hash]['activated_by'] = username
        licenses[key_hash]['activated_by_id'] = user_id
        licenses[key_hash]['activation_date'] = datetime.now().isoformat()
        save_licenses(licenses)
        return True
    return False

def create_new_license(admin_token, duration_days=None):
    new_key = generate_license_key()
    licenses = load_licenses()
    key_hash = hash_key(new_key)
    
    license_data = {
        'key': new_key,
        'used': False,
        'created': datetime.now().isoformat(),
        'created_by': admin_username,
        'duration_days': duration_days,
        'expires_at': None
    }
    
    if duration_days and duration_days > 0:
        expires = datetime.now() + timedelta(days=duration_days)
        license_data['expires_at'] = expires.isoformat()
        license_data['duration_type'] = get_duration_label(duration_days)
    else:
        license_data['duration_type'] = 'lifetime'
    
    licenses[key_hash] = license_data
    save_licenses(licenses)
    return new_key, license_data.get('duration_type', 'lifetime')

def get_duration_label(days):
    if days == 1:
        return '1 day'
    elif days == 7:
        return '1 week'
    elif days == 30:
        return '1 month'
    elif days == 90:
        return '3 months'
    elif days == 365:
        return '1 year'
    elif days == 3650:
        return 'lifetime'
    else:
        return f'{days} days'

def check_admin_access(username, user_id):
    return username.lower() == admin_username.lower() or str(user_id) == admin_user_id

# =============================================================================
# token persistence system
# =============================================================================

def save_token_secure(token):
    try:
        encoded = base64.b85encode(token.encode()).decode()
        with open(token_file, 'w') as f:
            f.write(encoded)
        return True
    except Exception as e:
        print(f"error saving token: {e}")
        return False

def load_token_secure():
    if not os.path.exists(token_file):
        return None
    try:
        with open(token_file, 'r') as f:
            encoded = f.read()
        token = base64.b85decode(encoded.encode()).decode()
        return token
    except:
        return None

def clear_saved_token():
    if os.path.exists(token_file):
        os.remove(token_file)
        return True
    return False

# =============================================================================
# discord api helpers
# =============================================================================

def get_headers(token):
    return {
        "authorization": token,
        "content-type": "application/json",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "accept": "*/*",
        "accept-language": "en-us,en;q=0.9"
    }

def api_request(method, url, headers, data=None, timeout=30):
    try:
        if method == "get":
            return requests.get(url, headers=headers, timeout=timeout)
        elif method == "post":
            return requests.post(url, headers=headers, json=data, timeout=timeout)
        elif method == "delete":
            return requests.delete(url, headers=headers, timeout=timeout)
        elif method == "patch":
            return requests.patch(url, headers=headers, json=data, timeout=timeout)
        elif method == "put":
            return requests.put(url, headers=headers, json=data, timeout=timeout)
    except Exception as e:
        class FakeResponse:
            status_code = 0
            text = str(e)
            def json(self):
                return {}
        return FakeResponse()

def download_image_as_base64(url):
    try:
        if not url:
            return None
        if url.startswith('//'):
            url = 'https:' + url
        elif url.startswith('/'):
            url = 'https://cdn.discordapp.com' + url
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return base64.b64encode(response.content).decode('utf-8')
        return None
    except:
        return None

def get_icon_url(guild_id, icon_hash):
    if not icon_hash:
        return None
    size = 512
    if icon_hash.startswith('a_'):
        return f"https://cdn.discordapp.com/icons/{guild_id}/{icon_hash}.gif?size={size}"
    return f"https://cdn.discordapp.com/icons/{guild_id}/{icon_hash}.png?size={size}"

# =============================================================================
# kivy screens
# =============================================================================

class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        # title
        title = Label(
            text='[b]screw cloner[/b]\ndiscord server cloner',
            markup=True,
            font_size='24sp',
            size_hint_y=None,
            height=80
        )
        layout.add_widget(title)
        
        # token input
        self.token_input = TextInput(
            hint_text='enter discord token',
            multiline=False,
            password=True,
            size_hint_y=None,
            height=50
        )
        layout.add_widget(self.token_input)
        
        # buttons
        btn_layout = GridLayout(cols=2, spacing=10, size_hint_y=None, height=50)
        
        login_btn = Button(text='login')
        login_btn.bind(on_press=self.do_login)
        btn_layout.add_widget(login_btn)
        
        saved_token = load_token_secure()
        if saved_token:
            auto_btn = Button(text='auto-login')
            auto_btn.bind(on_press=self.auto_login)
            btn_layout.add_widget(auto_btn)
        
        layout.add_widget(btn_layout)
        
        # status label
        self.status_label = Label(
            text='enter your discord token to continue',
            size_hint_y=None,
            height=40
        )
        layout.add_widget(self.status_label)
        
        # admin note
        if saved_token:
            note = Label(
                text='saved session found',
                color=(0.5, 0.5, 0.5, 1),
                size_hint_y=None,
                height=30
            )
            layout.add_widget(note)
        
        self.add_widget(layout)
    
    def do_login(self, instance):
        token = self.token_input.text.strip()
        if not token:
            self.status_label.text = 'token required!'
            self.status_label.color = (1, 0, 0, 1)
            return
        
        self.status_label.text = 'verifying token...'
        self.status_label.color = (1, 1, 1, 1)
        
        Clock.schedule_once(lambda dt: self.verify_token(token), 0.1)
    
    def auto_login(self, instance):
        saved_token = load_token_secure()
        if saved_token:
            self.status_label.text = 'auto-logging in...'
            Clock.schedule_once(lambda dt: self.verify_token(saved_token), 0.1)
    
    def verify_token(self, token):
        headers = get_headers(token)
        
        try:
            resp = api_request("get", "https://discord.com/api/v9/users/@me", headers)
            
            if resp.status_code == 200:
                user = resp.json()
                username = user.get('username')
                user_id = user.get('id')
                
                # save token
                save_token_secure(token)
                
                # check admin
                if check_admin_access(username, user_id):
                    self.status_label.text = f'admin: {username}'
                    self.status_label.color = (0, 1, 0, 1)
                    Clock.schedule_once(lambda dt: self.show_admin_menu(token, headers), 0.5)
                else:
                    # regular user - check license
                    Clock.schedule_once(lambda dt: self.show_license_check(token, headers, username, user_id), 0.5)
            else:
                self.status_label.text = f'invalid token: {resp.status_code}'
                self.status_label.color = (1, 0, 0, 1)
        except Exception as e:
            self.status_label.text = f'error: {str(e)}'
            self.status_label.color = (1, 0, 0, 1)
    
    def show_admin_menu(self, token, headers):
        app = App.get_running_app()
        app.token = token
        app.headers = headers
        app.is_admin = True
        self.manager.current = 'admin_menu'
    
    def show_license_check(self, token, headers, username, user_id):
        app = App.get_running_app()
        app.token = token
        app.headers = headers
        app.username = username
        app.user_id = user_id
        self.manager.current = 'license'


class LicenseScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(
            text='[b]license activation[/b]',
            markup=True,
            font_size='20sp',
            size_hint_y=None,
            height=60
        )
        layout.add_widget(title)
        
        # key input
        self.key_input = TextInput(
            hint_text='XXXX-XXXX-XXXX-XXXX',
            multiline=False,
            size_hint_y=None,
            height=50
        )
        layout.add_widget(self.key_input)
        
        # activate button
        activate_btn = Button(text='activate', size_hint_y=None, height=50)
        activate_btn.bind(on_press=self.activate)
        layout.add_widget(activate_btn)
        
        # status
        self.status_label = Label(
            text='enter your license key',
            size_hint_y=None,
            height=40
        )
        layout.add_widget(self.status_label)
        
        # exit button
        exit_btn = Button(text='exit', size_hint_y=None, height=50)
        exit_btn.bind(on_press=lambda x: App.get_running_app().stop())
        layout.add_widget(exit_btn)
        
        self.add_widget(layout)
    
    def activate(self, instance):
        key = self.key_input.text.strip().upper()
        
        if not re.match(r'^[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}$', key):
            self.status_label.text = 'invalid key format!'
            self.status_label.color = (1, 0, 0, 1)
            return
        
        valid, data = validate_license(key)
        
        if not valid:
            self.status_label.text = f'license error: {data}'
            self.status_label.color = (1, 0, 0, 1)
            return
        
        app = App.get_running_app()
        if activate_license(key, app.username, app.user_id):
            self.status_label.text = 'license activated!'
            self.status_label.color = (0, 1, 0, 1)
            Clock.schedule_once(lambda dt: self.go_to_servers(), 1)
        else:
            self.status_label.text = 'activation failed!'
            self.status_label.color = (1, 0, 0, 1)
    
    def go_to_servers(self):
        self.manager.current = 'servers'


class AdminMenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(
            text='[b]admin menu[/b]',
            markup=True,
            font_size='24sp',
            size_hint_y=None,
            height=60
        )
        layout.add_widget(title)
        
        # buttons
        btn_layout = GridLayout(cols=1, spacing=10, size_hint_y=None, height=200)
        
        admin_panel_btn = Button(text='admin panel (generate keys)')
        admin_panel_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'admin_panel'))
        btn_layout.add_widget(admin_panel_btn)
        
        clone_btn = Button(text='clone server')
        clone_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'servers'))
        btn_layout.add_widget(clone_btn)
        
        logout_btn = Button(text='logout')
        logout_btn.bind(on_press=self.logout)
        btn_layout.add_widget(logout_btn)
        
        exit_btn = Button(text='exit')
        exit_btn.bind(on_press=lambda x: App.get_running_app().stop())
        btn_layout.add_widget(exit_btn)
        
        layout.add_widget(btn_layout)
        
        # welcome
        app = App.get_running_app()
        self.welcome_label = Label(
            text=f'welcome admin',
            size_hint_y=None,
            height=40
        )
        layout.add_widget(self.welcome_label)
        
        self.add_widget(layout)
    
    def on_enter(self):
        self.welcome_label.text = f'welcome {admin_username}'
    
    def logout(self, instance):
        clear_saved_token()
        self.manager.current = 'login'


class AdminPanelScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(
            text='[b]admin panel[/b]\ngenerate license keys',
            markup=True,
            font_size='20sp',
            size_hint_y=None,
            height=80
        )
        layout.add_widget(title)
        
        # duration selection
        duration_label = Label(text='select duration:', size_hint_y=None, height=30)
        layout.add_widget(duration_label)
        
        self.duration_buttons = GridLayout(cols=2, spacing=5, size_hint_y=None, height=200)
        
        durations = [
            ('1 day', 1),
            ('7 days', 7),
            ('30 days', 30),
            ('90 days', 90),
            ('365 days', 365),
            ('lifetime', None)
        ]
        
        self.selected_duration = None
        
        for label, days in durations:
            btn = Button(text=label)
            btn.days = days
            btn.bind(on_press=self.select_duration)
            self.duration_buttons.add_widget(btn)
        
        layout.add_widget(self.duration_buttons)
        
        # generate button
        self.generate_btn = Button(
            text='generate key',
            size_hint_y=None,
            height=50,
            disabled=True
        )
        self.generate_btn.bind(on_press=self.generate_key)
        layout.add_widget(self.generate_btn)
        
        # result
        self.result_label = Label(
            text='select duration and generate',
            size_hint_y=None,
            height=60
        )
        layout.add_widget(self.result_label)
        
        # stats
        self.stats_label = Label(
            text='loading stats...',
            size_hint_y=None,
            height=40
        )
        layout.add_widget(self.stats_label)
        
        # back button
        back_btn = Button(text='back', size_hint_y=None, height=50)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'admin_menu'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def on_enter(self):
        self.update_stats()
    
    def update_stats(self):
        licenses = load_licenses()
        total = len(licenses)
        used = sum(1 for v in licenses.values() if v.get('used', False))
        available = total - used
        self.stats_label.text = f'total: {total} | used: {used} | available: {available}'
    
    def select_duration(self, instance):
        self.selected_duration = instance.days
        self.generate_btn.disabled = False
        self.generate_btn.text = f'generate {instance.text} key'
    
    def generate_key(self, instance):
        if self.selected_duration is None:
            key, duration = create_new_license('', None)
        else:
            key, duration = create_new_license('', self.selected_duration)
        
        self.result_label.text = f'[b]{key}[/b]\n({duration})'
        self.update_stats()


class ServersScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.guilds = []
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        title = Label(
            text='[b]select server[/b]',
            markup=True,
            font_size='20sp',
            size_hint_y=None,
            height=60
        )
        layout.add_widget(title)
        
        # scroll view for servers
        scroll = ScrollView()
        self.servers_layout = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.servers_layout.bind(minimum_height=self.servers_layout.setter('height'))
        scroll.add_widget(self.servers_layout)
        layout.add_widget(scroll)
        
        # refresh button
        refresh_btn = Button(text='refresh', size_hint_y=None, height=50)
        refresh_btn.bind(on_press=self.load_servers)
        layout.add_widget(refresh_btn)
        
        # back button
        back_btn = Button(text='back', size_hint_y=None, height=50)
        back_btn.bind(on_press=self.go_back)
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def on_enter(self):
        self.load_servers(None)
    
    def load_servers(self, instance):
        self.servers_layout.clear_widgets()
        
        app = App.get_running_app()
        headers = app.headers
        
        try:
            resp = api_request("get", "https://discord.com/api/v9/users/@me/guilds", headers)
            
            if resp.status_code == 200:
                self.guilds = resp.json()
                
                for i, guild in enumerate(self.guilds, 1):
                    name = guild['name']
                    guild_id = guild['id']
                    
                    btn = Button(
                        text=f'{i}. {name}',
                        size_hint_y=None,
                        height=50
                    )
                    btn.guild = guild
                    btn.bind(on_press=self.select_server)
                    self.servers_layout.add_widget(btn)
            else:
                error_label = Label(
                    text=f'error loading servers: {resp.status_code}',
                    color=(1, 0, 0, 1)
                )
                self.servers_layout.add_widget(error_label)
        except Exception as e:
            error_label = Label(
                text=f'error: {str(e)}',
                color=(1, 0, 0, 1)
            )
            self.servers_layout.add_widget(error_label)
    
    def select_server(self, instance):
        app = App.get_running_app()
        app.selected_guild = instance.guild
        self.manager.current = 'clone'
    
    def go_back(self, instance):
        app = App.get_running_app()
        if app.is_admin:
            self.manager.current = 'admin_menu'
        else:
            self.manager.current = 'license'


class CloneScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
        
        self.title_label = Label(
            text='[b]clone server[/b]',
            markup=True,
            font_size='20sp',
            size_hint_y=None,
            height=60
        )
        layout.add_widget(self.title_label)
        
        # new name input
        name_label = Label(text='new server name:', size_hint_y=None, height=30)
        layout.add_widget(name_label)
        
        self.name_input = TextInput(
            hint_text='leave empty for auto name',
            multiline=False,
            size_hint_y=None,
            height=50
        )
        layout.add_widget(self.name_input)
        
        # clone messages checkbox
        self.messages_checkbox = CheckBox(size_hint_y=None, height=40)
        checkbox_layout = BoxLayout(size_hint_y=None, height=40)
        checkbox_layout.add_widget(Label(text='clone messages:'))
        checkbox_layout.add_widget(self.messages_checkbox)
        layout.add_widget(checkbox_layout)
        
        # start button
        start_btn = Button(text='start cloning', size_hint_y=None, height=50)
        start_btn.bind(on_press=self.start_clone)
        layout.add_widget(start_btn)
        
        # status
        self.status_label = Label(
            text='ready to clone',
            size_hint_y=None,
            height=100
        )
        layout.add_widget(self.status_label)
        
        # back button
        back_btn = Button(text='back', size_hint_y=None, height=50)
        back_btn.bind(on_press=lambda x: setattr(self.manager, 'current', 'servers'))
        layout.add_widget(back_btn)
        
        self.add_widget(layout)
    
    def on_enter(self):
        app = App.get_running_app()
        if app.selected_guild:
            self.title_label.text = f"[b]clone: {app.selected_guild['name']}[/b]"
            self.name_input.text = f"{app.selected_guild['name']} clone"
    
    def start_clone(self, instance):
        app = App.get_running_app()
        guild = app.selected_guild
        headers = app.headers
        new_name = self.name_input.text.strip()
        clone_messages = self.messages_checkbox.active
        
        if not new_name:
            new_name = f"{guild['name']} clone"
        
        self.status_label.text = 'cloning in progress...\nthis may take a while'
        Clock.schedule_once(lambda dt: self.do_clone(guild, headers, new_name, clone_messages), 0.1)
    
    def do_clone(self, guild, headers, new_name, clone_messages):
        try:
            guild_id = guild['id']
            
            # protect screw co
            if guild['name'] == "Screw Co.":
                self.status_label.text = 'error: this server is protected'
                self.status_label.color = (1, 0, 0, 1)
                return
            
            # create server
            self.status_label.text = 'creating new server...'
            create_data = {"name": new_name}
            create_resp = api_request("post", "https://discord.com/api/v9/guilds", headers, create_data)
            
            if create_resp.status_code in [200, 201]:
                new_guild = create_resp.json()
                new_guild_id = new_guild['id']
                self.status_label.text = f'server created: {new_name}'
                
                # get data
                guild_details = api_request("get", f"https://discord.com/api/v9/guilds/{guild_id}", headers).json()
                channels = api_request("get", f"https://discord.com/api/v9/guilds/{guild_id}/channels", headers).json()
                roles = api_request("get", f"https://discord.com/api/v9/guilds/{guild_id}/roles", headers).json()
                
                # clone roles
                self.status_label.text = 'copying roles...'
                roles_mapping = {}
                for role in reversed(roles):
                    if role['name'] != "@everyone":
                        role_data = {
                            "name": role['name'],
                            "permissions": str(role['permissions']),
                            "color": role['color'],
                            "hoist": role['hoist'],
                            "mentionable": role['mentionable']
                        }
                        resp = api_request("post", f"https://discord.com/api/v9/guilds/{new_guild_id}/roles", headers, role_data)
                        if resp.status_code in [200, 201]:
                            new_role = resp.json()
                            roles_mapping[role['id']] = new_role['id']
                        time.sleep(0.5)
                
                # clone categories and channels
                categories = [c for c in channels if c['type'] == 4]
                others = [c for c in channels if c['type'] != 4]
                
                category_mapping = {}
                
                self.status_label.text = 'copying categories...'
                for cat in sorted(categories, key=lambda c: c['position']):
                    data = {
                        "name": cat['name'],
                        "type": 4,
                        "permission_overwrites": cat.get('permission_overwrites', [])
                    }
                    resp = api_request("post", f"https://discord.com/api/v9/guilds/{new_guild_id}/channels", headers, data)
                    if resp.status_code in [200, 201]:
                        new_cat = resp.json()
                        category_mapping[cat['id']] = new_cat['id']
                    time.sleep(0.5)
                
                self.status_label.text = 'copying channels...'
                for ch in sorted(others, key=lambda c: c['position']):
                    ch_data = {
                        "name": ch['name'],
                        "type": ch['type'],
                        "parent_id": category_mapping.get(ch.get('parent_id')),
                        "topic": ch.get('topic'),
                        "nsfw": ch.get('nsfw', False),
                        "rate_limit_per_user": ch.get('rate_limit_per_user', 0),
                        "permission_overwrites": ch.get('permission_overwrites', [])
                    }
                    if ch.get('bitrate'):
                        ch_data['bitrate'] = ch['bitrate']
                    if ch.get('user_limit') is not None:
                        ch_data['user_limit'] = ch['user_limit']
                    
                    resp = api_request("post", f"https://discord.com/api/v9/guilds/{new_guild_id}/channels", headers, ch_data)
                    time.sleep(0.4)
                
                self.status_label.text = f'[b]clone complete![/b]\n{new_name}'
                self.status_label.color = (0, 1, 0, 1)
            else:
                self.status_label.text = f'error creating server: {create_resp.status_code}'
                self.status_label.color = (1, 0, 0, 1)
        
        except Exception as e:
            self.status_label.text = f'error: {str(e)}'
            self.status_label.color = (1, 0, 0, 1)


# =============================================================================
# main app
# =============================================================================

class ScrewClonerApp(App):
    token = StringProperty('')
    headers = None
    is_admin = False
    username = ''
    user_id = ''
    selected_guild = None
    
    def build(self):
        Window.clearcolor = (0.1, 0.1, 0.1, 1)
        
        sm = ScreenManager()
        sm.add_widget(LoginScreen(name='login'))
        sm.add_widget(LicenseScreen(name='license'))
        sm.add_widget(AdminMenuScreen(name='admin_menu'))
        sm.add_widget(AdminPanelScreen(name='admin_panel'))
        sm.add_widget(ServersScreen(name='servers'))
        sm.add_widget(CloneScreen(name='clone'))
        
        return sm


if __name__ == '__main__':
    ScrewClonerApp().run()

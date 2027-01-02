"""WinCurl 3-adapted IRC matchmaking & JSON relay for B.O.A.R.D., Freeskate & Balloon Battle."""

import base64
import json
import queue
import random
import socket
import sys
import threading
import time
import zlib

IRC_HOST = "irc.rizon.net"
IRC_PORT = 6667
CHAN_PREFIX = "#pbgf_"
LOBBY_CHAN = "#pbgf_lobby"


class PBGFIRCManager:
    """Head-to-head Rizon IRC room browser, handshake, and rate-limited JSON relay."""

    def __init__(self):
        self.sock = None
        self._conn_id = 0
        self._lock = None if (sys.platform == "emscripten") else threading.Lock()
        self.running = False
        self.connecting = False
        self.matched = False
        self.joined_channel = False
        self.username = ""
        self.opponent = ""
        self.channel = "#pbgf_shedbar"
        self.room_display = ""
        self.connection_error = ""
        self.tx_queue = queue.Queue()
        self.rx_queue = queue.Queue()
        self.is_host = False
        self.mode = "PLAY"  # PLAY or BROWSE
        self.match_type = "BOARD"  # BOARD, FREESKATE, BATTLE
        self.level_idx = 3
        self.local_board_cfg = {}
        self.opponent_board_cfg = {}
        self._last_pose_tx = 0.0

    def connect(
        self,
        username,
        is_host,
        room_name="",
        mode="PLAY",
        match_type="BOARD",
        level_idx=3,
        board_cfg=None,
    ):
        self.close()

        clean_user = "".join(c for c in str(username) if c.isalnum())[:10]
        self.username = f"PB_{clean_user}" if clean_user else f"PB_ToolShedGuy{random.randint(10, 99)}"

        safe_room = "".join(c for c in str(room_name) if c.isalnum())[:18] or "shedbar"
        self.channel = f"{CHAN_PREFIX}{safe_room}"
        self.room_display = f"'{safe_room}'"

        self.tx_queue = queue.Queue()
        self.rx_queue = queue.Queue()
        self.opponent = ""
        self.matched = False
        self.joined_channel = False
        self.connection_error = ""
        self.is_host = bool(is_host)
        self.mode = mode
        self.match_type = match_type
        self.level_idx = int(level_idx)
        self.local_board_cfg = dict(board_cfg or {})
        self.opponent_board_cfg = {}
        self._last_pose_tx = 0.0
        self._browse_lists_done = 0
        self.connecting = True
        self.running = True

        if sys.platform == "emscripten":
            self.connecting = False
            self.running = False
            self.connection_error = "IRC sockets unsupported in Web build (play solo vs Bots!)"
            return

        if self._lock:
            with self._lock:
                self._conn_id += 1
                conn_id = self._conn_id
        else:
            self._conn_id += 1
            conn_id = self._conn_id
        threading.Thread(target=self._irc_thread, args=(conn_id,), daemon=True).start()

    @staticmethod
    def encode_msg(msg_dict):
        raw = json.dumps(msg_dict, separators=(",", ":")).encode("utf-8")
        return "Z" + base64.b64encode(zlib.compress(raw)).decode("ascii")

    @staticmethod
    def decode_msg(msg_content):
        if msg_content.startswith("Z"):
            raw = zlib.decompress(base64.b64decode(msg_content[1:])).decode("utf-8")
            return json.loads(raw)
        return json.loads(msg_content)

    def _irc_thread(self, conn_id):
        def is_active():
            return self.running and self._conn_id == conn_id

        sock = None

        def safe_send(line_str):
            if sock is not None and is_active():
                sock.sendall((line_str + "\r\n").encode("utf-8"))

        browse_done = False
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10.0)
            sock.connect((IRC_HOST, IRC_PORT))
            if self._lock:
                with self._lock:
                    if not is_active():
                        return
                    self.sock = sock
            else:
                if not is_active():
                    return
                self.sock = sock

            sock.settimeout(0.05)
            safe_send(f"NICK {self.username}")
            safe_send(f"USER {self.username} 8 * :PlasticBoard v0.7")

            buffer = ""
            registered = False
            last_hello_time = 0.0

            def hello_payload():
                return self.encode_msg(
                    {
                        "cmd": "hello",
                        "match_type": self.match_type,
                        "level_idx": self.level_idx,
                        "board": self.local_board_cfg,
                    }
                )

            while is_active():
                if self.mode not in ("BROWSE", "LOBBY") and not self.is_host and self.joined_channel and not self.matched:
                    if time.time() - last_hello_time >= 2.5:
                        safe_send(f"PRIVMSG {self.channel} :{hello_payload()}")
                        last_hello_time = time.time()

                while not self.tx_queue.empty():
                    msg = self.tx_queue.get_nowait()
                    if isinstance(msg, dict) and msg.get("cmd") == "_raw_lobby":
                        text_out = str(msg.get("text", "")).strip()[:180]
                        if text_out:
                            safe_send(f"PRIVMSG {LOBBY_CHAN} :{text_out}")
                    elif self.matched and self.opponent:
                        safe_send(f"PRIVMSG {self.opponent} :{self.encode_msg(msg)}")

                try:
                    chunk = sock.recv(4096)
                except socket.timeout:
                    continue
                except OSError:
                    if not is_active():
                        break
                    raise

                if not chunk:
                    if is_active() and not browse_done:
                        if self.mode == "BROWSE":
                            self.rx_queue.put({"cmd": "server_list_error", "error": "Disconnected from IRC server"})
                            self.rx_queue.put({"cmd": "server_list_done"})
                        else:
                            self.connection_error = "Disconnected from IRC server"
                            if self.matched:
                                self.rx_queue.put({"cmd": "opponent_left"})
                    break

                buffer += chunk.decode("utf-8", errors="ignore")
                while "\r\n" in buffer:
                    line, buffer = buffer.split("\r\n", 1)
                    if not line:
                        continue
                    parts = line.split(" ")
                    if parts[0] == "PING":
                        ping_arg = line.split(" ", 1)[1] if " " in line else ""
                        safe_send(f"PONG {ping_arg}")
                    elif parts[0] == "ERROR":
                        err_msg = line.split(" :", 1)[1] if " :" in line else line
                        if is_active() and not browse_done:
                            self.connection_error = err_msg
                            if self.mode == "BROWSE":
                                self.rx_queue.put({"cmd": "server_list_error", "error": err_msg})
                                self.rx_queue.put({"cmd": "server_list_done"})
                            elif self.matched:
                                self.rx_queue.put({"cmd": "opponent_left"})
                        self.running = False
                        break
                    elif len(parts) > 1 and parts[1] == "433":
                        base = self.username[:10]
                        self.username = f"{base}{random.randint(100, 999)}"
                        safe_send(f"NICK {self.username}")
                    elif len(parts) > 1 and parts[1] in ("001", "376", "422"):
                        if not registered:
                            registered = True
                            if self.mode == "BROWSE":
                                safe_send(f"LIST {CHAN_PREFIX}*")
                                safe_send("LIST #wincurl*")
                            elif self.mode == "LOBBY":
                                safe_send(f"JOIN {LOBBY_CHAN}")
                            else:
                                safe_send(f"JOIN {self.channel}")
                    elif len(parts) > 2 and parts[1] == "JOIN":
                        sender = parts[0].split("!")[0].lstrip(":")
                        chan = parts[2].lstrip(":")
                        if self.mode == "LOBBY" and chan.lower() == LOBBY_CHAN:
                            if sender.lower() == self.username.lower():
                                self.joined_channel = True
                                self.connecting = False
                                self.rx_queue.put({"cmd": "lobby_chat", "sender": "SYSTEM", "text": f"Connected to public {LOBBY_CHAN} on {IRC_HOST}!"})
                            else:
                                self.rx_queue.put({"cmd": "lobby_chat", "sender": "JOIN", "text": f"{sender} entered {LOBBY_CHAN}"})
                        elif chan.lower() == self.channel.lower():
                            self.channel = chan
                            if sender.lower() == self.username.lower():
                                self.joined_channel = True
                                self.connecting = False
                                if self.is_host and self.channel.lower() != LOBBY_CHAN:
                                    safe_send(f"TOPIC {self.channel} :PBGF v0.7 {self.match_type} Lvl {self.level_idx + 1}")
                                    safe_send(f"JOIN {LOBBY_CHAN}")
                                    safe_send(f"PRIVMSG {LOBBY_CHAN} :[HOST] {self.username} opened {self.channel} ({self.match_type} Lvl {self.level_idx + 1})")
                                    safe_send(f"PART {LOBBY_CHAN}")
                                elif not self.is_host and not self.matched:
                                    safe_send(f"PRIVMSG {self.channel} :{hello_payload()}")
                                    last_hello_time = time.time()
                            elif not self.is_host and self.joined_channel and not self.matched:
                                safe_send(f"PRIVMSG {self.channel} :{hello_payload()}")
                                last_hello_time = time.time()
                    elif len(parts) > 4 and parts[1] == "353":
                        chan_n = parts[4]
                        names_s = line.split(" :", 1)[1] if " :" in line else ""
                        if chan_n.lower() == LOBBY_CHAN and names_s:
                            self.rx_queue.put({"cmd": "lobby_names", "names": [n.lstrip("@+%&~") for n in names_s.split() if n]})
                    elif len(parts) > 1 and parts[1] in ("471", "473", "474", "475", "403"):
                        err_msg = line.split(" :", 1)[1] if " :" in line else f"IRC error {parts[1]}"
                        self.connection_error = err_msg
                        self.running = False
                        break
                    elif len(parts) > 3 and parts[1] == "322":
                        chan_name = parts[3]
                        try:
                            users = int(parts[4])
                        except Exception:
                            users = 0
                        topic = line.split(" :", 1)[1] if " :" in line else ""
                        low_c = chan_name.lower()
                        if low_c.startswith(CHAN_PREFIX):
                            self.rx_queue.put({"cmd": "server_list_item", "game": "PBGF", "room": chan_name[len(CHAN_PREFIX):], "users": users, "topic": topic})
                        elif low_c.startswith("#wincurl"):
                            self.rx_queue.put({"cmd": "server_list_item", "game": "WinCurl 3", "room": chan_name, "users": users, "topic": topic})
                    elif len(parts) > 1 and parts[1] == "323":
                        if getattr(self, "_browse_lists_done", 0) < 1:
                            self._browse_lists_done = 1
                            continue
                        self._browse_lists_done = 0
                        browse_done = True
                        self.rx_queue.put({"cmd": "server_list_done"})
                        try:
                            sock.sendall(b"QUIT :Browse done\r\n")
                        except Exception:
                            pass
                        self.running = False
                        self.connecting = False
                        break
                    elif len(parts) > 2 and parts[1] in ("PART", "QUIT", "KICK"):
                        sender = parts[3] if (parts[1] == "KICK" and len(parts) > 3) else parts[0].split("!")[0].lstrip(":")
                        if self.opponent and sender.lower() == self.opponent.lower():
                            self.rx_queue.put({"cmd": "opponent_left"})
                    elif len(parts) > 3 and parts[1] == "PRIVMSG":
                        sender = parts[0].split("!")[0].lstrip(":")
                        target = parts[2]
                        msg_content = line.split(" :", 1)[1] if " :" in line else parts[3]
                        if msg_content.startswith("\x01VERSION\x01"):
                            safe_send(f"NOTICE {sender} :\x01VERSION PlasticBoardGotFingered v0.7.0\x01")
                            continue
                        if target.lower() == LOBBY_CHAN:
                            self.rx_queue.put({"cmd": "lobby_chat", "sender": sender, "text": msg_content[:180]})
                            continue
                        try:
                            msg_data = self.decode_msg(msg_content)
                            if self.is_host and target.lower() == self.channel.lower() and msg_data.get("cmd") == "hello":
                                if not self.matched:
                                    self.opponent = sender
                                    self.matched = True
                                    self.opponent_board_cfg = msg_data.get("board", {})
                                    ack = self.encode_msg(
                                        {
                                            "cmd": "hello_ack",
                                            "match_type": self.match_type,
                                            "level_idx": self.level_idx,
                                            "board": self.local_board_cfg,
                                        }
                                    )
                                    safe_send(f"PRIVMSG {self.opponent} :{ack}")
                                    self.rx_queue.put({"cmd": "matched", "opponent": sender, "board": self.opponent_board_cfg})
                            elif not self.is_host and not self.matched and msg_data.get("cmd") == "hello_ack":
                                self.opponent = sender
                                self.matched = True
                                self.opponent_board_cfg = msg_data.get("board", {})
                                self.rx_queue.put(
                                    {
                                        "cmd": "matched",
                                        "opponent": sender,
                                        "match_type": msg_data.get("match_type", self.match_type),
                                        "level_idx": msg_data.get("level_idx", self.level_idx),
                                        "board": self.opponent_board_cfg,
                                    }
                                )
                            elif self.opponent and sender.lower() == self.opponent.lower():
                                self.rx_queue.put(msg_data)
                        except Exception:
                            pass
        except Exception as e:
            if is_active() and not browse_done:
                self.connection_error = str(e)
                if self.mode == "BROWSE":
                    self.rx_queue.put({"cmd": "server_list_error", "error": str(e)})
                    self.rx_queue.put({"cmd": "server_list_done"})
        finally:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass
            if self._lock:
                with self._lock:
                    if self._conn_id == conn_id:
                        self.running = False
                        self.connecting = False
                        if self.sock is sock:
                            self.sock = None
            else:
                if self._conn_id == conn_id:
                    self.running = False
                    self.connecting = False
                    if self.sock is sock:
                        self.sock = None

    def send_action(self, data_dict):
        if self.matched or (isinstance(data_dict, dict) and data_dict.get("cmd") == "_raw_lobby"):
            self.tx_queue.put(data_dict)

    def send_lobby_chat(self, text):
        if self.running and self.joined_channel:
            self.tx_queue.put({"cmd": "_raw_lobby", "text": str(text)[:180]})

    def send_pose(self, x, y, z, yaw, pitch, roll, balloons=3, shield_t=0.0, turbo_t=0.0, score=0, trick="", min_interval=0.11):
        """Rate-limited board transform sync safe against IRC Excess Flood."""
        if not self.matched:
            return
        now = time.monotonic()
        if now - self._last_pose_tx < min_interval:
            return
        self._last_pose_tx = now
        self.tx_queue.put(
            {
                "cmd": "pose",
                "x": round(x, 1),
                "y": round(y, 1),
                "z": round(z, 1),
                "yaw": round(yaw, 3),
                "pitch": round(pitch, 3),
                "roll": round(roll, 3),
                "bal": int(balloons),
                "sh": round(shield_t, 1),
                "tb": round(turbo_t, 1),
                "sc": int(score),
                "tr": str(trick)[:24],
            }
        )

    def receive_action(self):
        try:
            return self.rx_queue.get_nowait()
        except queue.Empty:
            return None

    def close(self):
        if self._lock:
            with self._lock:
                self._conn_id += 1
                self.running = False
                self.matched = False
                self.connecting = False
                self.joined_channel = False
                if self.sock is not None:
                    try:
                        self.sock.close()
                    except Exception:
                        pass
                    self.sock = None
        else:
            self._conn_id += 1
            self.running = False
            self.matched = False
            self.connecting = False
            self.joined_channel = False
            if self.sock is not None:
                try:
                    self.sock.close()
                except Exception:
                    pass
                self.sock = None

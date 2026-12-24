"""NetHack 3.6.7 (nle 1.3.0) as one world: many seeded games in one process, the whole keyboard as buttons,
reward = change of the in-game score, and a finished game is followed by the next one at once.

    envs = open(16, seed=0)                      # list of 16 running games
    see = look(envs)                             # what they show now: dict of arrays, one row per game
    see, reward, end = step_all(envs, actions)   # actions: 16 numbers in range(len(KEYS))
    close_all(envs)
"""
import ctypes, _ctypes, os
import numpy as np
from nle import nethack as nh

KEYS = tuple(dict.fromkeys(map(int, nh.ACTIONS)))       # 118 keys: the 121 buttons of NetHackChallenge without its 3 repeats
NAMES = tuple(nh.action_id_to_type(k) for k in KEYS)    # e.g. 'Command.EAT'; button 65 is Command.QUIT (then y ends the game)
WATCH = ('chars', 'colors', 'message', 'blstats', 'inv_letters', 'inv_glyphs', 'inv_strs', 'misc')
SCORE, TURN = nh.NLE_BL_SCORE, nh.NLE_BL_TIME           # places in blstats
ESC, SPACE = 27, 32                                     # space closes every --More-- and menu, Enter leaves read-only menus open
LIMIT = 5_000                                           # so many buttons without a passing game turn: the game is given up
                                                        # (NetHackChallenge does the same: its count to 10,000 runs double)


def open(num, seed, easy=True, watch=WATCH, who='Agent-@'):
    """Start num games. Game n of row i depends on (seed, i, n) only, not on num, the clock or other games.
    easy=True:  --More--, menus, text windows and typed-text prompts are closed for the player; single-key questions
                are left to him, but the same question is not put twice. All texts of the step stand in message.
    easy=False: every key goes to the game as in NetHackChallenge. Menus are then visible in tty_chars only,
                so add 'tty_chars', 'tty_colors', 'tty_cursor' to watch.
    who: 'Agent-@' is a random hero, 'Agent-val-dwa-law-fem' a fixed one."""
    keys = tuple(dict.fromkeys((*watch, 'blstats', 'message', 'misc', 'program_state')))
    block = {k: np.zeros((num, *nh.OBSERVATION_DESC[k]['shape']), nh.OBSERVATION_DESC[k]['dtype']) for k in keys}
    envs = []
    for i in range(num):
        game = nh.Nethack(observation_keys=keys, playername=who, ttyrec=None, fix_moon_phase=True)
        see = {k: v[i] for k, v in block.items()}
        game._pynethack.set_buffers(**see)              # the game writes straight into row i of the block
        envs.append(dict(game=game, see=see, block=block, watch=watch, row=i, seed=seed, n=0, easy=easy, last=None))
        start(envs[-1])
    return envs


def start(e):
    """Next game of this row."""
    game, see = e['game'], e['see']
    core, disp = map(int, np.random.SeedSequence((e['seed'], e['row'], e['n'])).generate_state(2, np.uint64))
    game.set_initial_seeds(core, disp, False)           # before every reset: nle uses given seeds once
    game.reset()
    while not see['program_state'][3]: game.step(ESC if see['misc'][1] else SPACE)      # first screens
    lib = ctypes.CDLL(game.dlpath, mode=os.RTLD_LAZY | os.RTLD_NOLOAD)      # the hero's birthday is the wall clock and decides
    ctypes.c_long.in_dll(lib, 'ubirthday').value = core >> 33               # shopkeepers, prices and ants: take it from the seed
    _ctypes.dlclose(lib._handle)                        # must be given back, or the next reset ends the process
    e.update(n=e['n'] + 1, score=int(see['blstats'][SCORE]), turn=int(see['blstats'][TURN]), idle=0, asked=None)


def press(e, key):
    """One key, and in easy mode the keys that lead back to the map or to a new question. True: the game is over."""
    game, see, asked, said = e['game'], e['see'], e['asked'], []
    flags, state, message = see['misc'], see['program_state'], see['message']
    done = game.step(key)[1]
    for _ in range(1000):                               # far above any real chain of screens: it can never hang
        if done: break
        text = message.tobytes().rstrip(b'\0')
        if state[0]: key = SPACE if flags[2] else ESC                       # final screens after death or quitting
        elif not e['easy']: break
        elif flags[2]: key = SPACE; said.append(text)                       # --More--, menu, text window
        elif flags[1] or text[:2] == b'# ': key = ESC                       # typed text; the # prompt has no flag
        elif flags[0] and text == asked: key = ESC                          # wrong answer, the same question again
        else: break
        done = game.step(key)[1]
    e['asked'] = text if not done and flags[0] else None
    if any(said) and not done:                          # newest text first, then what was closed on the way
        text = b'  '.join(t for t in (text, *said) if t)[:message.size]
        message[:] = 0; message[:len(text)] = np.frombuffer(text, np.uint8)
    return done


def step_all(envs, actions):
    """One button per game -> dict of arrays (row = game), score change float32, end bool (row then shows the new game)."""
    reward, end = np.zeros(len(envs), np.float32), np.zeros(len(envs), bool)
    for i, (e, a) in enumerate(zip(envs, actions)):
        done, now = press(e, KEYS[a]), e['see']['blstats']
        if not done:                                    # after the end blstats are zero; the last step pays 0 as in nle
            score, turn = int(now[SCORE]), int(now[TURN])
            reward[i] = score - e['score']
            e.update(score=score, turn=turn, idle=e['idle'] + 1 if turn == e['turn'] else 0)
        if done or e['idle'] >= LIMIT:
            e['last'] = (e['game'].how_done().name if done else 'GIVEN_UP', e['score'], e['turn'])
            end[i] = True; start(e)
    return look(envs), reward, end


def look(envs):
    """What the games show now, copied; envs may be any part of one list from open()."""
    rows = [e['row'] for e in envs]
    return {k: envs[0]['block'][k].take(rows, 0) for k in envs[0]['watch']}


def close_all(envs):
    for e in envs: e['game'].close()

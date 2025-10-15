# snake_game.py
# Classic Nokia-style Snake implemented with Dash.
# Ready for deployment on Render/Heroku
# Visit: https://your-app-domain.com/

import os
from dash import Dash, html, dcc, Output, Input, State, ctx
import random

# ----- Configuration -----
ROWS = 20
COLS = 20
TICK_MS = 125  # ~8 updates per second
CELL_SIZE_PX = 18
START_LENGTH = 3

# ----- Utility helpers -----
def random_empty_cell(exclude):
    tries = 0
    while True:
        rc = (random.randrange(ROWS), random.randrange(COLS))
        if rc not in exclude:
            return rc
        tries += 1
        if tries > ROWS * COLS * 2:
            for r in range(ROWS):
                for c in range(COLS):
                    if (r,c) not in exclude:
                        return (r,c)

def initial_state():
    mid_r = ROWS // 2
    mid_c = COLS // 2
    snake = [(mid_r, mid_c - i) for i in range(START_LENGTH)][::-1]
    direction = (0, 1)
    food = random_empty_cell(set(snake))
    return {
        "snake": snake,
        "dir": direction,
        "food": food,
        "score": 0,
        "running": True,
        "game_over": False
    }

# ----- App and front-end JS -----
app = Dash(__name__)
server = app.server

app.index_string = """
<!doctype html>
<html>
    <head>
        {%metas%}
        <title>Classic Snake (Nokia style)</title>
        {%favicon%}
        {%css%}
        <style>
            body {
                background: #111;
                color: #0f0;
                font-family: "Courier New", Courier, monospace;
            }
        </style>
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
        <script>
            window.last_key = "";
            document.addEventListener('keydown', function(e) {
                const allowed = ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','w','a','s','d','W','A','S','D'];
                if (allowed.includes(e.key)) {
                    window.last_key = e.key;
                    e.preventDefault();
                }
            });
            window.addEventListener('load', function() {
                const root = document.getElementById('root') || document.body;
                if (root) {
                    root.tabIndex = -1;
                    try { root.focus(); } catch(e){}
                }
            });
        </script>
    </body>
</html>
"""

# ----- Layout -----
app.layout = html.Div(
    [
        html.Div(
            [
                html.H2("Snake — Classic Nokia Style", style={"margin":"6px 0 2px 0"}),
                html.Div(id="score-text", children="Score: 0", style={"fontSize":"16px", "marginBottom":"6px"}),
                html.Button("Restart", id="restart-btn", n_clicks=0, style={"marginRight":"10px"}),
                html.Span("Use arrow keys or WASD to control.", style={"opacity":"0.8", "fontSize":"12px"})
            ],
            style={"textAlign":"center", "color":"#0f0", "marginBottom":"8px"}
        ),

        html.Div(
            id="game-area",
            children=[],
            style={
                "display":"grid",
                "gridTemplateRows": f"repeat({ROWS}, {CELL_SIZE_PX}px)",
                "gridTemplateColumns": f"repeat({COLS}, {CELL_SIZE_PX}px)",
                "gap":"1px",
                "background":"#000",
                "padding":"6px",
                "width": f"{COLS * (CELL_SIZE_PX + 1) + 12}px",
                "margin":"0 auto",
                "border":"6px solid #222",
                "borderRadius":"6px",
            },
            tabIndex=0,
        ),

        dcc.Store(id="game-store", data=initial_state()),
        dcc.Store(id="key-store", data=""),
        dcc.Interval(id="tick", interval=TICK_MS, n_intervals=0),
        html.Div(id="game-over-overlay", children="", style={"textAlign":"center", "color":"#f00", "marginTop":"8px", "fontSize":"18px"}),

        html.Div(
            html.A(
                "https://linktr.ee/forestblue",
                href="https://linktr.ee/forestblue",
                target="_blank",
                style={
                    "color": "#0f0",
                    "textDecoration": "none",
                    "fontSize": "14px",
                    "marginTop": "12px",
                    "display": "block",
                    "textAlign": "center",
                }
            )
        ),

        html.Div(style={"height":"24px"})
    ],
    style={"maxWidth":"520px", "margin":"20px auto", "color":"#0f0"}
)

# ----- Clientside callback -----
app.clientside_callback(
    """
    function(n) {
        return window.last_key || "";
    }
    """,
    Output("key-store", "data"),
    Input("tick", "n_intervals")
)

# ----- Server callback -----
@app.callback(
    Output("game-store", "data"),
    Output("score-text", "children"),
    Output("game-over-overlay", "children"),
    Input("tick", "n_intervals"),
    Input("restart-btn", "n_clicks"),
    State("game-store", "data"),
    State("key-store", "data"),
    prevent_initial_call=False
)
def game_tick(n_intervals, n_restarts, game_state, last_key):
    triggered = ctx.triggered_id
    if triggered == "restart-btn":
        state = initial_state()
        return state, f"Score: {state['score']}", ""

    state = game_state or initial_state()
    if state.get("game_over", False):
        return state, f"Score: {state['score']}", "GAME OVER — press Restart"

    key_map = {
        "ArrowUp": (-1, 0), "w": (-1,0), "W": (-1,0),
        "ArrowDown": (1, 0), "s": (-1,0), "S": (1,0),
        "ArrowLeft": (0, -1), "a": (0,-1), "A": (0,-1),
        "ArrowRight": (0, 1), "d": (0,1), "D": (0,1)
    }
    if last_key in key_map:
        new_dir = key_map[last_key]
        cur_dir = tuple(state["dir"])
        if (cur_dir[0] + new_dir[0], cur_dir[1] + new_dir[1]) != (0, 0):
            state["dir"] = new_dir

    # Move snake
    snake = [tuple(x) for x in state["snake"]]
    dr, dc = state["dir"]
    head = snake[-1]
    new_head = (head[0] + dr, head[1] + dc)

    # Wrap around edges
    r = new_head[0] % ROWS
    c = new_head[1] % COLS
    new_head = (r, c)

    # Self-collision
    if new_head in snake:
        state["game_over"] = True
        state["running"] = False
        return state, f"Score: {state['score']}", "GAME OVER — You ate yourself. Press Restart"

    snake.append(new_head)

    # Food
    if tuple(state["food"]) == new_head:
        state["score"] += 1
        snake_set = set(snake)
        state["food"] = random_empty_cell(snake_set)
    else:
        snake.pop(0)

    state["snake"] = snake
    return state, f"Score: {state['score']}", ""

# ----- Render grid -----
@app.callback(
    Output("game-area", "children"),
    Input("game-store", "data")
)
def render_grid(game_state):
    state = game_state or initial_state()
    snake = [tuple(x) for x in state["snake"]]
    head = snake[-1]
    food = tuple(state["food"])
    children = []
    snake_set = set(snake)
    for r in range(ROWS):
        for c in range(COLS):
            pos = (r, c)
            style = {
                "width": f"{CELL_SIZE_PX}px",
                "height": f"{CELL_SIZE_PX}px",
                "boxSizing": "border-box",
                "borderRadius": "2px",
            }
            if pos == head:
                style.update({"background": "#7CFC00"})
            elif pos in snake_set:
                style.update({"background": "#00A200"})
            elif pos == food:
                style.update({"background": "#ff3030"})
            else:
                style.update({"background": "#000000"})
            children.append(html.Div(style=style))
    return children

# ----- Run -----
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))

import cv2
import mediapipe as mp
import time
import math
import random


# ================= CONFIG =================

class HandVisualizer:
    CONNECTIONS = mp.solutions.hands.HAND_CONNECTIONS

    @staticmethod
    def draw(frame, hand_landmarks, gesture, mapped_y=None):
        h, w, _ = frame.shape

        xs, ys = [], []

        # Draw landmarks
        for i, lm in enumerate(hand_landmarks.landmark):
            x, y = int(lm.x * w), int(lm.y * h)
            xs.append(x)
            ys.append(y)
            cv2.circle(frame, (x, y), 4, (0, 255, 255), -1)

        # Draw skeleton
        for a, b in HandVisualizer.CONNECTIONS:
            x1, y1 = int(hand_landmarks.landmark[a].x * w), int(hand_landmarks.landmark[a].y * h)
            x2, y2 = int(hand_landmarks.landmark[b].x * w), int(hand_landmarks.landmark[b].y * h)
            cv2.line(frame, (x1, y1), (x2, y2), (255, 200, 100), 2)

        # Bounding box
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        cv2.rectangle(frame, (x_min-10, y_min-10), (x_max+10, y_max+10), (255, 100, 255), 2)

        # Palm center (average of wrist + MCPs)
        palm_ids = [0, 5, 9, 13, 17]
        px = sum(hand_landmarks.landmark[i].x for i in palm_ids) / 5
        py = sum(hand_landmarks.landmark[i].y for i in palm_ids) / 5
        cx, cy = int(px * w), int(py * h)

        cv2.circle(frame, (cx, cy), 8, (0, 0, 255), -1)
        cv2.putText(frame, "Palm Center", (cx + 10, cy),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

        # Paddle mapping line
        if mapped_y is not None:
            line_y = int(mapped_y / Config.GAME_H * h)
            cv2.line(frame, (0, line_y), (w, line_y), (100, 100, 255), 2)
            cv2.putText(frame, "Mapped Paddle Y", (10, line_y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 100, 255), 1)

        # Gesture label
        cv2.putText(frame, f"Gesture: {gesture}",
                    (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7,
                    (240, 240, 240), 2)


class Config:
    GAME_W, GAME_H = 900, 540
    CAM_W, CAM_H = 320, 540
    FPS = 60
    WIN_SCORE = 7

    PADDLE_W, PADDLE_H = 14, 90
    BALL_R = 8

    BALL_SPEED = 420
    MAX_BOUNCE = math.radians(60)
    AI_SPEED = 480

    BG = (18, 18, 28)
    PLAYER = (0, 255, 180)
    AI = (255, 80, 180)
    BALL = (120, 200, 255)
    TEXT = (240, 240, 240)
    MIDLINE = (80, 80, 120)

# ================= UTILS =================
class FPSLimiter:
    def __init__(self, fps):
        self.dt = 1 / fps
        self.last = time.time()

    def sync(self):
        now = time.time()
        sleep = self.dt - (now - self.last)
        if sleep > 0:
            time.sleep(sleep)
        self.last = time.time()

class EMA:
    def __init__(self, a=0.25):
        self.a = a
        self.v = None

    def update(self, x):
        self.v = x if self.v is None else self.a * x + (1 - self.a) * self.v
        return self.v

# ================= HAND TRACKER =================
class HandTracker:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.hands = mp.solutions.hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.6,
            min_tracking_confidence=0.6
        )

    def read(self):
        ok, frame = self.cap.read()
        if not ok:
            return None, None
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = self.hands.process(rgb)

        if not res.multi_hand_landmarks:
            return frame, None

        if res.multi_handedness[0].classification[0].label != "Right":
            return frame, None

        return frame, res.multi_hand_landmarks[0]

# ================= GESTURES =================
class Gesture:
    TIPS = [8, 12, 16, 20]
    PIPS = [6, 10, 14, 18]

    @staticmethod
    def detect(lm):
        fingers = sum(lm[t].y < lm[p].y for t, p in zip(Gesture.TIPS, Gesture.PIPS))
        if fingers >= 4: return "OPEN"
        if fingers == 2: return "TWO"
        if fingers == 0: return "FIST"
        return "OTHER"

# ================= ENTITIES =================
class Paddle:
    def __init__(self, x):
        self.x = x
        self.y = Config.GAME_H // 2 - Config.PADDLE_H // 2

    def clamp(self):
        self.y = max(0, min(self.y, Config.GAME_H - Config.PADDLE_H))

class Ball:
    def __init__(self):
        self.reset(random.choice([-1, 1]))

    def reset(self, direction):
        self.x = Config.GAME_W // 2
        self.y = Config.GAME_H // 2
        angle = random.uniform(-0.3, 0.3)
        self.vx = direction * Config.BALL_SPEED * math.cos(angle)
        self.vy = Config.BALL_SPEED * math.sin(angle)
        self.cooldown = time.time()

    def update(self, dt):
        if time.time() - self.cooldown < 0.5:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt

# ================= GAME =================
class Game:
    def __init__(self):
        self.player = Paddle(30)
        self.ai = Paddle(Config.GAME_W - 44)
        self.ball = Ball()
        self.score_p = 0
        self.score_ai = 0
        self.paused = True
        self.over = False
        self.last = time.time()

    def restart(self):
        self.score_p = self.score_ai = 0
        self.ball.reset(random.choice([-1, 1]))
        self.over = False
        self.paused = False
        self.last = time.time()

    def update(self):
        now = time.time()
        dt = min(now - self.last, 1/30)
        self.last = now

        self.ball.update(dt)

        # AI tracking
        center = self.ai.y + Config.PADDLE_H / 2
        if self.ball.y > center:
            self.ai.y += Config.AI_SPEED * dt
        else:
            self.ai.y -= Config.AI_SPEED * dt
        self.ai.clamp()

        self.collisions()

    def collisions(self):
        b = self.ball

        if b.y <= 0 or b.y >= Config.GAME_H:
            b.vy *= -1

        def paddle_bounce(paddle, direction):
            rel = (b.y - (paddle.y + Config.PADDLE_H / 2)) / (Config.PADDLE_H / 2)
            angle = rel * Config.MAX_BOUNCE
            b.vx = direction * Config.BALL_SPEED * math.cos(angle)
            b.vy = Config.BALL_SPEED * math.sin(angle)

        if self.player.x < b.x < self.player.x + Config.PADDLE_W:
            if self.player.y < b.y < self.player.y + Config.PADDLE_H:
                paddle_bounce(self.player, 1)

        if self.ai.x < b.x < self.ai.x + Config.PADDLE_W:
            if self.ai.y < b.y < self.ai.y + Config.PADDLE_H:
                paddle_bounce(self.ai, -1)

        if b.x < 0:
            self.score_ai += 1
            self.ball.reset(1)
        elif b.x > Config.GAME_W:
            self.score_p += 1
            self.ball.reset(-1)

        if self.score_p == Config.WIN_SCORE or self.score_ai == Config.WIN_SCORE:
            self.over = True
            self.paused = True

# ================= MAIN =================
def main():
    tracker = HandTracker()
    game = Game()
    smooth = EMA()
    fps = FPSLimiter(Config.FPS)

    while True:
        cam, hand = tracker.read()
        if cam is None:
            break

        cam = cv2.resize(cam, (Config.CAM_W, Config.CAM_H))
        gesture = "NONE"

        mapped_y = None

        if hand:
            lm = hand.landmark
            gesture = Gesture.detect(lm)

            palm_y = sum(lm[i].y for i in [0, 5, 9, 13, 17]) / 5
            target = palm_y * (Config.GAME_H - Config.PADDLE_H)
            mapped_y = target

            game.player.y = smooth.update(target)
            game.player.clamp()

            HandVisualizer.draw(cam, hand, gesture, mapped_y)


            if gesture == "TWO":
                if game.over:
                    game.restart()
                else:
                    game.paused = False
            elif gesture == "FIST":
                game.paused = True

        if not game.paused:
            game.update()

        # ---------- RENDER ----------
        frame = cv2.cvtColor(cam, cv2.COLOR_BGR2GRAY)
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        frame = cv2.resize(frame, (Config.GAME_W, Config.GAME_H))
        frame[:] = Config.BG

        for y in range(0, Config.GAME_H, 20):
            cv2.line(frame, (Config.GAME_W//2, y),
                     (Config.GAME_W//2, y+10), Config.MIDLINE, 2)

        cv2.rectangle(frame, (game.player.x, int(game.player.y)),
                      (game.player.x+Config.PADDLE_W, int(game.player.y+Config.PADDLE_H)),
                      Config.PLAYER, -1)

        cv2.rectangle(frame, (game.ai.x, int(game.ai.y)),
                      (game.ai.x+Config.PADDLE_W, int(game.ai.y+Config.PADDLE_H)),
                      Config.AI, -1)

        cv2.circle(frame, (int(game.ball.x), int(game.ball.y)),
                   Config.BALL_R, Config.BALL, -1)

        score = f"{game.score_p} : {game.score_ai}"
        cv2.putText(frame, score, (Config.GAME_W//2-40, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, Config.TEXT, 2)

        if game.over:
            msg = "YOU WIN!" if game.score_p == Config.WIN_SCORE else "AI WINS!"
            cv2.putText(frame, msg, (320, 270),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.2, Config.TEXT, 3)
            cv2.putText(frame, "✌ to restart", (340, 320),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, Config.TEXT, 2)

        combined = cv2.hconcat([frame, cam])
        cv2.imshow("Gesture Pong Pro", combined)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

        fps.sync()

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()

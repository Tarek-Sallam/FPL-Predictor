import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random


class FPLDQNAgent:
    def __init__(
        self,
        predictions_df,
        initial_budget=100.0,
        lr=1e-4,
        gamma=0.99,
        epsilon_start=1.0,
        epsilon_end=0.01,
        epsilon_decay=1000,
        buffer_capacity=10000,
    ):
        self.predictions_df = predictions_df
        self.initial_team = None
        self.initial_budget = initial_budget
        self.squad_size = 15
        self.position_limits = {"GK": 2, "DEF": 5, "MID": 5, "FWD": 3}
        self.max_players_per_club = 3
        self.action_dim = 8
        self.state_dim = None
        self.policy_net = None
        self.target_net = None
        self.optimizer = None
        self.lr = lr
        self.gamma = gamma
        self.epsilon_start = epsilon_start
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        self.steps_done = 0
        self.memory = deque(maxlen=buffer_capacity)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    def _build_network(self, state_dim, action_dim):
        return nn.Sequential(
            nn.Linear(state_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, action_dim),
        )

    def reset_episode(self, season, initial_team):
        if season is not None:
            self.current_season = season
            self.season_data = self.predictions_df[
                self.predictions_df["season"] == season
            ].copy()
            if "current_week" in self.season_data.columns and len(self.season_data) > 0:
                self.max_weeks = int(self.season_data["current_week"].max())
            elif (
                "target_week" in self.season_data.columns and len(self.season_data) > 0
            ):
                self.max_weeks = int(self.season_data["target_week"].max())
            else:
                self.max_weeks = 38
        else:
            self.season_data = self.predictions_df.copy()
            self.max_weeks = 38
        self.initial_team = list(initial_team)
        self.current_team = list(self.initial_team)
        self.budget = self.initial_budget
        self.chips_available = {"bench_boost": 1, "triple_captain": 1}
        self.free_transfers = 1
        self.total_points = 0
        self.current_week = 1
        state = self._get_state()
        if self.policy_net is None:
            self.state_dim = len(state)
            self._initialize_networks()
        return state

    def _initialize_networks(self):
        self.policy_net = self._build_network(self.state_dim, self.action_dim).to(
            self.device
        )
        self.target_net = self._build_network(self.state_dim, self.action_dim).to(
            self.device
        )
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.lr)

    def _select_starting_11(self, week):
        week_data = self.season_data[(self.season_data["target_week"] == week)]
        players_info = []
        for pid in self.current_team:
            df = week_data[week_data["player_id"] == pid]
            if len(df) > 0:
                r = df.iloc[0]
                players_info.append(
                    {
                        "player_id": pid,
                        "position": r.get("position", "MID"),
                        "pred": float(r.get("fpl_points_pred", 0.0)),
                    }
                )
            else:
                df2 = self.season_data[self.season_data["player_id"] == pid]
                if len(df2) > 0:
                    r = df2.sort_values("target_week", ascending=False).iloc[0]
                    players_info.append(
                        {
                            "player_id": pid,
                            "position": r.get("position", "MID"),
                            "pred": float(r.get("fpl_points_pred", 0.0)),
                        }
                    )
                else:
                    players_info.append(
                        {"player_id": pid, "position": "MID", "pred": 0.0}
                    )
        gks = [p for p in players_info if p["position"] == "GK"]
        defs = [p for p in players_info if p["position"] == "DEF"]
        mids = [p for p in players_info if p["position"] == "MID"]
        fwds = [p for p in players_info if p["position"] == "FWD"]
        gks.sort(key=lambda x: x["pred"], reverse=True)
        defs.sort(key=lambda x: x["pred"], reverse=True)
        mids.sort(key=lambda x: x["pred"], reverse=True)
        fwds.sort(key=lambda x: x["pred"], reverse=True)
        possible_formations = [(3, 4, 3), (3, 5, 2), (4, 4, 2), (4, 3, 3), (5, 3, 2)]
        best_sum = -1
        best_start = None
        for d, m, f in possible_formations:
            if len(gks) < 1:
                continue
            if len(defs) < d or len(mids) < m or len(fwds) < f:
                continue
            chosen = []
            chosen.append(gks[0]["player_id"])
            chosen.extend([p["player_id"] for p in defs[:d]])
            chosen.extend([p["player_id"] for p in mids[:m]])
            chosen.extend([p["player_id"] for p in fwds[:f]])
            if len(chosen) != 11:
                continue
            sum_pred = 0.0
            for pid in chosen:
                row = week_data[week_data["player_id"] == pid]
                if len(row) > 0:
                    sum_pred += float(row.iloc[0].get("fpl_points_pred", 0.0))
            if sum_pred > best_sum:
                best_sum = sum_pred
                best_start = chosen
        if best_start is None:
            sorted_all = sorted(players_info, key=lambda x: x["pred"], reverse=True)
            best_start = [p["player_id"] for p in sorted_all[:11]]
        bench = [p for p in self.current_team if p not in best_start]
        captain_id = (
            best_start[0]
            if best_start
            else (self.current_team[0] if self.current_team else None)
        )
        return best_start, captain_id

    def _get_player_row(self, pid, target_week):
        df = self.season_data[
            (self.season_data["player_id"] == pid)
            & (self.season_data["target_week"] == target_week)
        ]
        if len(df) > 0:
            return df.iloc[0]
        df2 = self.season_data[self.season_data["player_id"] == pid]
        if len(df2) > 0:
            return df2.sort_values("target_week", ascending=False).iloc[0]
        return None

    def _get_state(self):
        state = []
        state.append(self.current_week / max(1, self.max_weeks))
        state.append(self.budget / 100.0)
        state.append(min(self.free_transfers, 5) / 5.0)
        state.append(1 if self.chips_available.get("bench_boost", 0) > 0 else 0)
        state.append(1 if self.chips_available.get("triple_captain", 0) > 0 else 0)
        for player_id in self.current_team:
            for week_offset in range(5):
                target_week = min(self.current_week + week_offset, self.max_weeks)
                row = self._get_player_row(player_id, target_week)
                if row is not None:
                    state.append(float(row.get("fpl_points_pred", 0.0)) / 20.0)
                else:
                    state.append(0.0)
            row = self._get_player_row(player_id, self.current_week)
            if row is not None:
                state.append(float(row.get("price", 5.0)) / 15.0)
                pos = row.get("position", "MID")
                state.extend(
                    [
                        1 if pos == "GK" else 0,
                        1 if pos == "DEF" else 0,
                        1 if pos == "MID" else 0,
                        1 if pos == "FWD" else 0,
                    ]
                )
            else:
                state.extend([0.15, 0, 0, 0, 1])
        return np.array(state, dtype=np.float32)

    def _count_clubs(self, team):
        week_data = self.season_data
        club_map = {}
        if "team" in week_data.columns:
            club_map = {
                row["player_id"]: row["team"] for _, row in week_data.iterrows()
            }
        counts = {}
        for pid in team:
            club = club_map.get(pid, None)
            if club:
                counts[club] = counts.get(club, 0) + 1
        return counts

    def _apply_transfers(self, num_transfers):
        week = self.current_week
        week_data = self.season_data[self.season_data["target_week"] == week].copy()
        week_map = {row["player_id"]: row for _, row in week_data.iterrows()}
        team_players = []
        for pid in list(self.current_team):
            if pid in week_map:
                r = week_map[pid]
                team_players.append(
                    (
                        pid,
                        r.get("position", "MID"),
                        float(r.get("fpl_points_pred", 0.0)),
                        float(r.get("price", 5.0)),
                        r.get("team", None),
                    )
                )
            else:
                df = self.season_data[self.season_data["player_id"] == pid]
                if len(df) > 0:
                    r = df.sort_values("target_week", ascending=False).iloc[0]
                    team_players.append(
                        (
                            pid,
                            r.get("position", "MID"),
                            float(r.get("fpl_points_pred", 0.0)),
                            float(r.get("price", 5.0)),
                            r.get("team", None),
                        )
                    )
                else:
                    team_players.append((pid, "MID", 0.0, 5.0, None))
        team_set = set(self.current_team)
        candidates = []
        for _, row in week_data.iterrows():
            pid = row["player_id"]
            if pid in team_set:
                continue
            candidates.append(
                (
                    pid,
                    row.get("position", "MID"),
                    float(row.get("fpl_points_pred", 0.0)),
                    float(row.get("price", 5.0)),
                    row.get("team", None),
                )
            )
        candidates.sort(key=lambda x: x[2], reverse=True)
        transfers_done = 0
        team_players.sort(key=lambda x: x[2])
        for old_pid, old_pos, old_pred, old_price, old_club in team_players:
            if transfers_done >= num_transfers:
                break
            for new_pid, new_pos, new_pred, new_price, new_club in candidates:
                if transfers_done >= num_transfers:
                    break
                if new_pid in self.current_team:
                    continue
                price_diff = new_price - old_price
                if self.budget - price_diff < 0:
                    continue
                prospective_team = [p for p in self.current_team if p != old_pid] + [
                    new_pid
                ]
                pos_counts = {"GK": 0, "DEF": 0, "MID": 0, "FWD": 0}
                for pid in prospective_team:
                    row = self._get_player_row(pid, self.current_week)
                    pos = row.get("position", "MID") if row is not None else "MID"
                    pos_counts[pos] = pos_counts.get(pos, 0) + 1
                valid_positions = True
                for ptype, limit in self.position_limits.items():
                    if pos_counts.get(ptype, 0) > limit:
                        valid_positions = False
                        break
                if not valid_positions:
                    continue
                club_counts = self._count_clubs(prospective_team)
                if (
                    new_club is not None
                    and club_counts.get(new_club, 0) > self.max_players_per_club
                ):
                    continue
                self.current_team.remove(old_pid)
                self.current_team.append(new_pid)
                self.budget -= price_diff
                transfers_done += 1
        return transfers_done

    def step(self, action):
        reward = 0.0
        info = {"chip_used": None, "transfer_cost": 0}
        last_state = self._get_state()
        if action == 0:
            pass
        elif 1 <= action <= 5:
            transfers_needed = action
            hits = max(0, transfers_needed - self.free_transfers)
            reward -= hits * 4
            info["transfer_cost"] = hits * 4
            applied = self._apply_transfers(transfers_needed)
            self.free_transfers = max(0, self.free_transfers - transfers_needed)
        elif action == 6:
            if self.chips_available.get("bench_boost", 0) > 0:
                self.chips_available["bench_boost"] = 0
                info["chip_used"] = "bench_boost"
        elif action == 7:
            if self.chips_available.get("triple_captain", 0) > 0:
                self.chips_available["triple_captain"] = 0
                info["chip_used"] = "triple_captain"
        starting_11, captain_id = self._select_starting_11(self.current_week)
        week_data = self.season_data[
            self.season_data["target_week"] == self.current_week
        ]
        weekly_points = 0.0
        for player_id in starting_11:
            player_data = week_data[week_data["player_id"] == player_id]
            if len(player_data) > 0:
                points = float(player_data.iloc[0].get("fpl_points_pred", 0.0))
                if player_id == captain_id:
                    if info["chip_used"] == "triple_captain":
                        points *= 3
                    else:
                        points *= 2
                weekly_points += points
        if info["chip_used"] == "bench_boost":
            bench = [p for p in self.current_team if p not in starting_11]
            for player_id in bench:
                player_data = week_data[week_data["player_id"] == player_id]
                if len(player_data) > 0:
                    weekly_points += float(
                        player_data.iloc[0].get("fpl_points_pred", 0.0)
                    )
        reward += weekly_points
        self.total_points += weekly_points
        info["weekly_points"] = weekly_points
        self.current_week += 1
        if self.current_week <= self.max_weeks:
            self.free_transfers = min(5, self.free_transfers + 1)
        done = self.current_week > self.max_weeks
        if not done:
            next_state = self._get_state()
        else:
            next_state = last_state
        self.store_transition(last_state, action, reward, next_state, done)
        return next_state, reward, done, info

    def select_action(self, state, training=True):
        if training and random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            q_values = self.policy_net(state_tensor)
            return int(q_values.argmax().item())

    def store_transition(self, state, action, reward, next_state, done):
        self.memory.append((state, int(action), float(reward), next_state, bool(done)))

    def train_step(self, batch_size=64):
        if len(self.memory) < batch_size:
            return None
        batch = random.sample(self.memory, batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)
        states = torch.FloatTensor(np.array(states)).to(self.device)
        actions = torch.LongTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).to(self.device)
        next_states = torch.FloatTensor(np.array(next_states)).to(self.device)
        dones = torch.FloatTensor([1.0 if d else 0.0 for d in dones]).to(self.device)
        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1)).squeeze()
        with torch.no_grad():
            next_q = self.target_net(next_states).max(1)[0]
            target_q = rewards + (1.0 - dones) * self.gamma * next_q
        loss = nn.MSELoss()(current_q, target_q)
        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 1.0)
        self.optimizer.step()
        self.steps_done += 1
        self.epsilon = max(
            self.epsilon_end,
            self.epsilon_end
            + (self.epsilon_start - self.epsilon_end)
            * np.exp(-self.steps_done / self.epsilon_decay),
        )
        return loss.item()

    def update_target_network(self):
        self.target_net.load_state_dict(self.policy_net.state_dict())

    def train(
        self,
        train_seasons,
        initial_teams,
        num_episodes,
        batch_size,
        target_update,
    ):
        episode_rewards = []
        losses = []
        total_steps = 0
        for episode in range(num_episodes):
            season = train_seasons[episode % len(train_seasons)]
            initial_team = initial_teams[episode % len(initial_teams)]
            state = self.reset_episode(season, initial_team)
            episode_reward = 0.0
            episode_losses = []
            done = False
            while not done:
                action = self.select_action(state, training=True)
                next_state, reward, done, info = self.step(action)
                loss = self.train_step(batch_size)
                if loss is not None:
                    episode_losses.append(loss)
                state = next_state
                episode_reward += reward
                total_steps += 1
                if total_steps % target_update == 0:
                    self.update_target_network()
            episode_rewards.append(episode_reward)
            if episode_losses:
                losses.append(np.mean(episode_losses))
        return episode_rewards, losses

    def evaluate(self, test_season, initial_team, verbose=True):
        state = self.reset_episode(test_season, initial_team)
        total_reward = 0.0
        actions_taken = []
        weekly_details = []
        done = False
        while not done:
            action = self.select_action(state, training=False)
            next_state, reward, done, info = self.step(action)
            actions_taken.append(action)
            weekly_details.append(
                {
                    "week": self.current_week - 1,
                    "action": action,
                    "points": info["weekly_points"],
                    "transfer_cost": info["transfer_cost"],
                    "chip_used": info["chip_used"],
                    "reward": reward,
                }
            )
            if verbose:
                action_names = [
                    "Roll",
                    "1 Transfer",
                    "2 Transfers",
                    "3 Transfers",
                    "4 Transfers",
                    "5 Transfers",
                    "Bench Boost",
                    "Triple Captain",
                ]
                print(
                    f"Week {self.current_week - 1}: {action_names[action]} | Points: {info['weekly_points']:.1f} | Cost: {info['transfer_cost']} | Chip: {info['chip_used'] or 'None'} | Reward: {reward:.1f}"
                )
            total_reward += reward
            state = next_state
        return {
            "total_points": self.total_points,
            "total_reward": total_reward,
            "weekly_details": weekly_details,
            "actions": actions_taken,
            "chips_remaining": self.chips_available,
        }

    def save(self, path):
        torch.save(
            {
                "policy_net": self.policy_net.state_dict(),
                "target_net": self.target_net.state_dict(),
                "optimizer": self.optimizer.state_dict(),
                "steps_done": self.steps_done,
                "epsilon": self.epsilon,
                "state_dim": self.state_dim,
            },
            path,
        )
        print(f"Model saved to {path}")

    def load(self, path):
        checkpoint = torch.load(path, map_location=self.device)
        if self.policy_net is None:
            self.state_dim = checkpoint["state_dim"]
            self._initialize_networks()
        self.policy_net.load_state_dict(checkpoint["policy_net"])
        self.target_net.load_state_dict(checkpoint["target_net"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.steps_done = checkpoint["steps_done"]
        self.epsilon = checkpoint["epsilon"]
        print(f"Model loaded from {path}")

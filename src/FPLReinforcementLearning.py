import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim
from collections import deque
import random
import pandas as pd


class FPLDQNAgent:
    def __init__(
        self,
        predictions_df,
        device="cpu",
        initial_budget=100.0,
        lr=1e-4,
        gamma=0.99,
        epsilon_start=1.0,
        epsilon_end=0.01,
        epsilon_decay=1000,
        buffer_capacity=10000,
        lookahead_weeks=10,
        top_k_per_position=3,
    ):
        self.predictions_df = predictions_df
        self.initial_budget = initial_budget
        self.remaining_budget = initial_budget
        self.squad_size = 15
        self.position_limits = {"GK": 2, "DEF": 5, "MID": 5, "FWD": 3}
        self.max_players_per_club = 3
        self.action_dim = 8
        self.state_dim = None
        self.lr = lr
        self.gamma = gamma
        self.epsilon_start = epsilon_start
        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay
        self.steps_done = 0
        self.memory = deque(maxlen=buffer_capacity)
        self.device = torch.device(device)
        self.policy_net = None
        self.target_net = None
        self.optimizer = None
        self.lookahead_weeks = lookahead_weeks
        self.top_k_per_position = top_k_per_position

    def _build_network(self, input_dim, output_dim):
        return nn.Sequential(
            nn.Linear(input_dim, 512),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, output_dim),
        )

    def _initialize_networks(self):
        self.policy_net = self._build_network(self.state_dim, self.action_dim).to(
            self.device
        )
        self.target_net = self._build_network(self.state_dim, self.action_dim).to(
            self.device
        )
        self.target_net.load_state_dict(self.policy_net.state_dict())
        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=self.lr)

    def reset_episode(self, season, initial_team):
        self.season_data = self.predictions_df[
            self.predictions_df["season"] == season
        ].copy()
        self.max_weeks = 38
        self.current_week = 1
        self.current_team = list(initial_team)
        self.initial_team = list(initial_team)
        self.free_transfers = 0
        self.chips_available = {"bench_boost": 1, "triple_captain": 1}
        self.total_pred_points = 0
        self.total_actual_points = 0
        self._update_week_data()
        self.player_prices = dict(
            zip(
                self.current_team,
                [
                    (
                        float(self.week_data_indexed.loc[pid]["price"])
                        if pid in self.week_data_indexed.index
                        else 0.0
                    )
                    for pid in self.current_team
                ],
            )
        )
        self.team_position_cache = {}
        for pid in self.current_team:
            self.team_position_cache[pid] = self.week_data_indexed.loc[pid]["position"]

        self.remaining_budget = self.initial_budget - sum(self.player_prices.values())
        state = self._get_state()
        if self.policy_net is None:
            self.state_dim = len(state)
            self._initialize_networks()
        return state

    def _update_week_data(self):
        self.week_data = self.season_data[
            self.season_data["week"] == self.current_week
        ].copy()
        self.week_data_indexed = self.week_data.set_index("player_id")
        self.pred_cache = {
            pid: row[[f"week_{w}_fpl_points_pred" for w in range(1, 39)]].values
            for pid, row in self.week_data_indexed.iterrows()
        }
        self.actual_cache = {
            pid: row[[f"week_{w}_fpl_points" for w in range(1, 39)]].values
            for pid, row in self.week_data_indexed.iterrows()
        }

    def _get_top_available_players(self):
        """Get top K available players for each position based on predicted points."""
        positions = ["GK", "DEF", "MID", "FWD"]
        top_players = {}

        for pos in positions:
            available = self.week_data[
                (self.week_data["position"] == pos)
                & (~self.week_data["player_id"].isin(self.current_team))
            ].copy()

            if len(available) == 0:
                top_players[pos] = []
                continue

            available["avg_pred_points"] = available["player_id"].apply(
                lambda pid: np.mean(
                    [
                        self.pred_cache.get(pid, np.zeros(38))[
                            min(self.current_week + w - 1, 37)
                        ]
                        for w in range(self.lookahead_weeks)
                    ]
                )
            )

            top = available.nlargest(self.top_k_per_position, "avg_pred_points")
            top_players[pos] = top.to_dict("records")

        return top_players

    def _get_state(self):
        """Build state representation with extended lookahead and market visibility."""
        state = [
            self.current_week / self.max_weeks,
            self.remaining_budget / 100.0,
            min(self.free_transfers, 5) / 5.0,
            1 if self.chips_available.get("bench_boost", 0) > 0 else 0,
            1 if self.chips_available.get("triple_captain", 0) > 0 else 0,
        ]

        for pid in self.current_team:
            points_array = self.pred_cache.get(pid, np.zeros(38))
            for w_offset in range(self.lookahead_weeks):
                week_idx = min(self.current_week + w_offset, 37)
                state.append(float(points_array[week_idx]) / 20.0)

            row = (
                self.week_data_indexed.loc[pid]
                if pid in self.week_data_indexed.index
                else None
            )
            price = float(row["price"]) if row is not None else 0.0
            state.append(price / 15.0)
            pos = row["position"] if row is not None else "MID"
            state.extend([1 if pos == t else 0 for t in ["GK", "DEF", "MID", "FWD"]])

        # Top available players features
        top_available = self._get_top_available_players()

        for pos in ["GK", "DEF", "MID", "FWD"]:
            players = top_available.get(pos, [])

            for i in range(self.top_k_per_position):
                if i < len(players):
                    player = players[i]
                    pid = player["player_id"]
                    points_array = self.pred_cache.get(pid, np.zeros(38))
                    for w_offset in range(self.lookahead_weeks):
                        week_idx = min(self.current_week + w_offset, 37)
                        state.append(float(points_array[week_idx]) / 20.0)

                    state.append(float(player["price"]) / 15.0)
                    avg_points = np.mean(
                        [
                            points_array[min(self.current_week + w - 1, 37)]
                            for w in range(self.lookahead_weeks)
                        ]
                    )
                    value = avg_points / max(float(player["price"]), 0.1)
                    state.append(value / 2.0)  # Normalize value metric

                else:
                    state.extend([0.0] * (self.lookahead_weeks + 2))

        return np.array(state, dtype=np.float32)

    def _select_starting_11(self, week):
        players_info = []
        for pid in self.current_team:
            row = (
                self.week_data_indexed.loc[pid]
                if pid in self.week_data_indexed.index
                else None
            )
            pred = (
                float(self.pred_cache.get(pid, np.zeros(38))[week - 1])
                if row is not None
                else 0.0
            )
            pos = self.team_position_cache.get(pid, "MID")
            players_info.append({"player_id": pid, "position": pos, "pred": pred})
        gks = [p for p in players_info if p["position"] == "GK"]
        defs = [p for p in players_info if p["position"] == "DEF"]
        mids = [p for p in players_info if p["position"] == "MID"]
        fwds = [p for p in players_info if p["position"] == "FWD"]
        gks.sort(key=lambda x: x["pred"], reverse=True)
        defs.sort(key=lambda x: x["pred"], reverse=True)
        mids.sort(key=lambda x: x["pred"], reverse=True)
        fwds.sort(key=lambda x: x["pred"], reverse=True)
        starting = [gks[0]["player_id"]]  # 1 GK
        starting += [p["player_id"] for p in defs[:3]]  # at least 3 DEF
        starting += [p["player_id"] for p in mids[:2]]  # at least 2 MID
        starting += [p["player_id"] for p in fwds[:1]]  # at least 1 FWD
        chosen_ids = set(starting)
        remaining_players = sorted(
            [p for p in players_info if p["player_id"] not in chosen_ids],
            key=lambda x: x["pred"],
            reverse=True,
        )
        while len(starting) < 11 and remaining_players:
            starting.append(remaining_players.pop(0)["player_id"])

        captain_id = max(
            starting, key=lambda pid: self.pred_cache.get(pid, np.zeros(38))[week - 1]
        )

        return starting, captain_id

    def step(self, action):
        reward = 0.0
        pred_points = 0.0
        actual_points = 0.0
        info = {"chip_used": None, "transfer_cost": 0}
        state = self._get_state()
        if 1 <= action <= 5:
            hits = max(0, action - self.free_transfers)
            info["transfer_cost"] = hits * 4
            pred_points -= hits * 4
            actual_points -= hits * 4
            self._apply_transfers(action)
            self.free_transfers = max(0, self.free_transfers - action)
        elif action == 6 and self.chips_available.get("bench_boost", 0) > 0:
            self.chips_available["bench_boost"] = 0
            info["chip_used"] = "bench_boost"
        elif action == 7 and self.chips_available.get("triple_captain", 0) > 0:
            self.chips_available["triple_captain"] = 0
            info["chip_used"] = "triple_captain"

        starting_11, captain = self._select_starting_11(self.current_week)
        for pid in starting_11:
            pred_points += self.pred_cache.get(pid, np.zeros(38))[
                self.current_week - 1
            ] * (
                3
                if (pid == captain and info["chip_used"] == "triple_captain")
                else (2 if pid == captain else 1)
            )
            actual_points += self.actual_cache.get(pid, np.zeros(38))[
                self.current_week - 1
            ] * (
                3
                if (pid == captain and info["chip_used"] == "triple_captain")
                else (2 if pid == captain else 1)
            )
        if info["chip_used"] == "bench_boost":
            bench = [p for p in self.current_team if p not in starting_11]
            for pid in bench:
                pred_points += self.pred_cache.get(pid, np.zeros(38))[
                    self.current_week - 1
                ]
                actual_points += self.actual_cache.get(pid, np.zeros(38))[
                    self.current_week - 1
                ]

        reward = actual_points / 20.0
        self.total_pred_points += pred_points
        self.total_actual_points += actual_points
        info["weekly_pred_points"] = pred_points
        info["weekly_actual_points"] = actual_points
        self.current_week += 1
        if self.current_week <= self.max_weeks:
            self.free_transfers = min(5, self.free_transfers + 1)
        self._update_week_data()
        new_player_prices = dict(
            zip(
                self.current_team,
                [
                    (
                        float(self.week_data_indexed.loc[pid]["price"])
                        if pid in self.week_data_indexed.index
                        else 0.0
                    )
                    for pid in self.current_team
                ],
            )
        )
        self.player_prices.update(
            {
                pid: price
                for pid, price in new_player_prices.items()
                if price != 0.0 and price < self.player_prices.get(pid, float("inf"))
            }
        )
        done = self.current_week > self.max_weeks
        next_state = self._get_state() if not done else state
        self.store_transition(state, action, reward, next_state, done)
        return next_state, reward, done, info

    def _apply_transfers(self, num_transfers):
        week = self.current_week
        transfers_done = 0

        team_players = []
        for pid in self.current_team:
            if pid not in self.week_data_indexed.index:
                continue
            row = self.week_data_indexed.loc[pid]
            pred = np.mean(
                [
                    float(self.pred_cache.get(pid, np.zeros(38))[min(week + w - 1, 37)])
                    for w in range(self.lookahead_weeks)
                ]
            )
            current_market_price = float(row["price"])
            sell_price = self.player_prices.get(pid, current_market_price)
            pos = row["position"]
            club = row["team_id"]
            team_players.append((pid, pos, pred, sell_price, club))

        team_players.sort(key=lambda x: x[2])

        for old_pid, old_pos, old_pred, old_sell_price, old_club in team_players:
            if transfers_done >= num_transfers:
                break

            candidates = []
            for _, row in self.week_data.iterrows():
                candidate_pid = int(row["player_id"])
                if candidate_pid in self.current_team:
                    continue
                if row["position"] != old_pos:
                    continue

                pred = np.mean(
                    [
                        float(
                            self.pred_cache.get(candidate_pid, np.zeros(38))[
                                min(week + w - 1, 37)
                            ]
                        )
                        for w in range(self.lookahead_weeks)
                    ]
                )
                buy_price = float(row["price"])
                club = row["team_id"]
                candidates.append((candidate_pid, pred, buy_price, club))

            candidates.sort(key=lambda x: x[1], reverse=True)

            for new_pid, new_pred, new_buy_price, new_club in candidates:
                available_budget = self.remaining_budget + old_sell_price
                if new_buy_price > available_budget:
                    continue

                if new_pred <= old_pred:
                    continue

                prospective_team = [p for p in self.current_team if p != old_pid] + [
                    new_pid
                ]

                club_counts = {}
                for pid in prospective_team:
                    if pid not in self.week_data_indexed.index:
                        continue
                    player_club = self.week_data_indexed.loc[pid]["team_id"]
                    club_counts[player_club] = club_counts.get(player_club, 0) + 1

                if (
                    new_club is not None
                    and club_counts.get(new_club, 0) > self.max_players_per_club
                ):
                    continue

                self.current_team.remove(old_pid)
                self.current_team.append(new_pid)
                self.remaining_budget = available_budget - new_buy_price
                del self.team_position_cache[old_pid]
                self.team_position_cache[new_pid] = self.week_data_indexed.loc[new_pid][
                    "position"
                ]

                del self.player_prices[old_pid]
                self.player_prices[new_pid] = new_buy_price

                transfers_done += 1
                break

        return transfers_done

    def select_action(self, state, training=True):
        if training and random.random() < self.epsilon:
            return random.randrange(self.action_dim)
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0).to(self.device)
            q_values = self.policy_net(state_tensor)
            return int(q_values.argmax().item())

    def store_transition(self, state, action, reward, next_state, done):
        self.memory.append(
            (
                torch.tensor(state, dtype=torch.float32),
                int(action),
                float(reward),
                torch.tensor(next_state, dtype=torch.float32),
                bool(done),
            )
        )

    def train_step(self, batch_size=128):
        if len(self.memory) < batch_size:
            return
        batch = random.sample(self.memory, batch_size)
        states, actions, rewards, next_states, dones = zip(*batch)
        states = torch.stack(states).to(self.device)
        actions = torch.LongTensor(actions).to(self.device)
        rewards = torch.FloatTensor(rewards).to(self.device)
        next_states = torch.stack(next_states).to(self.device)
        dones = torch.FloatTensor([1.0 if d else 0.0 for d in dones]).to(self.device)

        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1)).squeeze()
        with torch.no_grad():
            next_q = self.target_net(next_states).max(1)[0]
            target_q = rewards + (1 - dones) * self.gamma * next_q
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
        checkpoint = torch.load(path, map_location=self.device, weights_only=False)
        if self.policy_net is None:
            self.state_dim = checkpoint["state_dim"]
            self._initialize_networks()
        self.policy_net.load_state_dict(checkpoint["policy_net"])
        self.target_net.load_state_dict(checkpoint["target_net"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.steps_done = checkpoint["steps_done"]
        self.epsilon = checkpoint["epsilon"]
        print(f"Model loaded from {path}")

    def train(
        self,
        initial_teams_dict,
        seasons,
        num_episodes=100,
        batch_size=64,
        target_update=10,
    ):
        all_losses = []

        for episode in range(num_episodes):
            season = random.choice(seasons)
            initial_teams = initial_teams_dict.get(season)
            initial_team = random.choice(initial_teams)
            state = self.reset_episode(season, initial_team)
            done = False
            step = 0
            episode_reward = 0.0
            episode_losses = []
            predicted_points_list = []
            actual_points_list = []

            while not done:
                action = self.select_action(state, training=True)
                next_state, reward, done, info = self.step(action)
                episode_reward += reward
                predicted_points_list.append(info.get("weekly_pred_points", 0))
                actual_points_list.append(info.get("weekly_actual_points", 0))
                loss = self.train_step(batch_size)
                if loss is not None:
                    all_losses.append(loss)
                    episode_losses.append(loss)

                state = next_state
                step += 1

            if (episode + 1) % target_update == 0:
                self.update_target_network()

            # Episode summary
            total_loss = np.sum(episode_losses)
            avg_loss = np.mean(episode_losses) if episode_losses else 0.0
            total_predicted_points = np.sum(predicted_points_list)
            avg_predicted_points = (
                np.mean(predicted_points_list) if predicted_points_list else 0.0
            )
            total_actual_points = np.sum(actual_points_list)
            avg_actual_points = (
                np.mean(actual_points_list) if actual_points_list else 0.0
            )

            total_prices = sum(self.player_prices.values())
            print(f"\n{'='*60}")
            print(f"Episode {episode + 1}/{num_episodes} - Season: {season}")
            print(f"{'-'*60}")
            print(f"Total Reward: {episode_reward:.2f}")
            print(f"Total Loss: {total_loss:.6f}, Average Loss: {avg_loss:.6f}")
            print(
                f"Total Predicted Points: {total_predicted_points:.2f}, Average Predicted Points: {avg_predicted_points:.2f}"
            )
            print(
                f"Total Actual Points: {total_actual_points:.2f}, Average Actual Points: {avg_actual_points:.2f}"
            )
            print(f"Steps: {step}")
            print(f"Epsilon: {self.epsilon:.4f}")
            print(f"Final Total Prices: {total_prices:.2f}")
            print(f"{'='*60}\n")

        return all_losses

import pandas as pd
import pulp
import os
from typing import Dict, List, Tuple

class FPLOptimizer:
    """
    Integer Linear Programming optimizer for Fantasy Premier League team selection.
    """
    
    def __init__(self, data: pd.DataFrame, discount_factor: float = 1.0):
        """
        Initialize the optimizer with player data.
        
        Parameters:
        -----------
        data : pd.DataFrame
            DataFrame containing player information with columns:
            player_id, team_id, position, fpl_points_pred, value, target_week, name
        discount_factor : float, optional (default=1.0)
            Discount factor for future weeks. Values < 1.0 weight later weeks less.
            E.g., 0.99 means week 2 is worth 99% of week 1, week 3 is worth 98%, etc.
        """
        self.data = data
        self.discount_factor = discount_factor
        
        # Get unique players and their static attributes
        self.player_info = data.groupby('player_id', as_index=False).agg({
            'team_id': 'first',
            'position': 'first',
            'value': 'first',
            'name': 'first' if 'name' in data.columns else lambda x: ''
        })
        
        self.players = self.player_info['player_id'].tolist()
        self.n_players = len(self.players)
        
        # Get all weeks
        self.weeks = sorted(data['target_week'].unique())
        
        # Constants
        self.total_budget = 100
        self.roster_size = 15
        self.lineup_size = 11
        self.max_per_team = 3
        
        # Position requirements for roster
        self.roster_requirements = {
            'GK': 2,
            'DEF': 5,
            'MID': 5,
            'FWD': 3
        }
        
        # Minimum lineup requirements (for starting 11)
        self.lineup_requirements = {
            'GK': 1,
            'DEF': 3,
            'MID': 3,
            'FWD': 1
        }
    
    def optimize_single_week(self, target_week: int) -> Dict:
        """
        Optimize roster and lineup for a single specific week.
        
        Parameters:
        -----------
        target_week : int
            The week to optimize for
        
        Returns:
        --------
        dict : Contains selected roster, starting lineup, captain, and total points
        """
        # Filter data for the specific target week
        week_data = self.data[self.data['target_week'] == target_week].copy()
        
        # Create the optimization problem
        prob = pulp.LpProblem("FPL_Single_Week_Selection", pulp.LpMaximize)
        
        # Decision variables
        z = pulp.LpVariable.dicts("roster", self.players, cat='Binary')
        x = pulp.LpVariable.dicts("lineup", self.players, cat='Binary')
        y = pulp.LpVariable.dicts("captain", self.players, cat='Binary')
        
        # Create lookup dictionaries
        player_points = dict(zip(week_data['player_id'], week_data['fpl_points_pred']))
        player_value = dict(zip(self.player_info['player_id'], self.player_info['value']))
        player_position = dict(zip(self.player_info['player_id'], self.player_info['position']))
        player_team = dict(zip(self.player_info['player_id'], self.player_info['team_id']))
        
        # Objective function: Maximize points (regular points + captain bonus)
        prob += pulp.lpSum([player_points.get(j, 0) * x[j] for j in self.players]) + \
                pulp.lpSum([player_points.get(j, 0) * y[j] for j in self.players]), \
                "Total_Points"
        
        # CONSTRAINT 1: Exactly 15 players in roster
        prob += pulp.lpSum([z[j] for j in self.players]) == self.roster_size, \
                "Total_Roster_Size"
        
        # CONSTRAINT 2: Exactly 11 players in starting lineup
        prob += pulp.lpSum([x[j] for j in self.players]) == self.lineup_size, \
                "Total_Lineup_Size"
        
        # CONSTRAINT 3: Total cost must be within budget
        prob += pulp.lpSum([player_value[j] * z[j] for j in self.players]) <= self.total_budget, \
                "Budget_Constraint"
        
        # CONSTRAINT 4: Exactly one captain
        prob += pulp.lpSum([y[j] for j in self.players]) == 1, \
                "One_Captain"
        
        # CONSTRAINT 5: Captain must be in starting lineup
        for j in self.players:
            prob += y[j] <= x[j], f"Captain_In_Lineup_{j}"
        
        # CONSTRAINT 6: Players in lineup must be in roster
        for j in self.players:
            prob += x[j] <= z[j], f"Lineup_In_Roster_{j}"
        
        # CONSTRAINT 7: Roster position requirements (exact counts)
        for pos, count in self.roster_requirements.items():
            prob += pulp.lpSum([z[j] for j in self.players 
                               if player_position[j] == pos]) == count, \
                    f"Roster_Position_{pos}"
        
        # CONSTRAINT 8: Lineup position requirements (minimum counts)
        for pos, min_count in self.lineup_requirements.items():
            prob += pulp.lpSum([x[j] for j in self.players 
                               if player_position[j] == pos]) >= min_count, \
                    f"Lineup_Position_{pos}"
        
        # CONSTRAINT 9: Maximum 3 players per Premier League team
        teams = self.player_info['team_id'].unique()
        for team in teams:
            prob += pulp.lpSum([z[j] for j in self.players 
                               if player_team[j] == team]) <= self.max_per_team, \
                    f"Max_Per_Team_{team}"
        
        # Solve the problem
        print(f"Solving optimization for Week {target_week}...")
        prob.solve(pulp.PULP_CBC_CMD(msg=0))
        
        # Extract results
        roster = [j for j in self.players if pulp.value(z[j]) == 1]
        lineup = [j for j in self.players if pulp.value(x[j]) == 1]
        captain = [j for j in self.players if pulp.value(y[j]) == 1][0]
        
        # Calculate total points
        total_points = sum([player_points.get(j, 0) for j in lineup]) + player_points.get(captain, 0)
        
        # Get detailed player information
        roster_details = self.player_info[self.player_info['player_id'].isin(roster)].copy()
        roster_details['in_lineup'] = roster_details['player_id'].isin(lineup)
        roster_details['is_captain'] = roster_details['player_id'] == captain
        roster_details['predicted_points'] = roster_details['player_id'].map(player_points).fillna(0)
        
        total_cost = roster_details['value'].sum()
        
        return {
            'status': pulp.LpStatus[prob.status],
            'target_week': target_week,
            'total_points': total_points,
            'total_cost': total_cost,
            'roster': roster_details.sort_values(['position', 'predicted_points'], 
                                                  ascending=[True, False]),
            'captain_id': captain
        }
    
    def optimize_full_season(self) -> Dict:
        """
        Optimize roster selection for week 1 and lineup/captain selection for all 38 weeks.
        The roster is fixed at week 1, but lineup and captaincy can change each week.
        
        Returns:
        --------
        dict : Contains selected roster, weekly lineups, weekly captains, and total points
        """
        # Create the optimization problem
        prob = pulp.LpProblem("FPL_Season_Optimization", pulp.LpMaximize)
        
        # Decision variables
        # z[j] = 1 if player j is in the roster (fixed for all weeks)
        z = pulp.LpVariable.dicts("roster", self.players, cat='Binary')
        
        # x[j,w] = 1 if player j is in the starting lineup for week w
        x = pulp.LpVariable.dicts("lineup", 
                                   [(j, w) for j in self.players for w in self.weeks], 
                                   cat='Binary')
        
        # y[j,w] = 1 if player j is the captain in week w
        y = pulp.LpVariable.dicts("captain", 
                                   [(j, w) for j in self.players for w in self.weeks], 
                                   cat='Binary')
        
        # Create lookup dictionaries
        player_position = dict(zip(self.player_info['player_id'], 
                                   self.player_info['position']))
        player_team = dict(zip(self.player_info['player_id'], 
                              self.player_info['team_id']))
        player_value = dict(zip(self.player_info['player_id'], 
                               self.player_info['value']))
        
        # Create a dictionary for predicted points by player and week
        player_points = {}
        for _, row in self.data.iterrows():
            player_points[(row['player_id'], row['target_week'])] = row['fpl_points_pred']
        
        # Objective function: Maximize total points across all weeks
        # Regular points + captain bonus for each week, with discount factor
        objective = []
        for w in self.weeks:
            discount = self.discount_factor ** (w - 1)  # Discount factor for week w
            for j in self.players:
                if (j, w) in player_points:
                    # Regular points for being in lineup (discounted)
                    objective.append(discount * player_points[(j, w)] * x[(j, w)])
                    # Captain bonus (additional points, since captain gets 2x)
                    objective.append(discount * player_points[(j, w)] * y[(j, w)])
        
        prob += pulp.lpSum(objective), "Total_Season_Points"
        
        #Roster Constraints
        
        # Exactly 15 players in roster
        prob += pulp.lpSum([z[j] for j in self.players]) == self.roster_size, \
                "Total_Roster_Size"
        
        # Total cost must be within budget
        prob += pulp.lpSum([player_value[j] * z[j] for j in self.players]) <= self.total_budget, \
                "Budget_Constraint"
        
        # Roster position requirements (exact counts)
        for pos, count in self.roster_requirements.items():
            prob += pulp.lpSum([z[j] for j in self.players 
                               if player_position[j] == pos]) == count, \
                    f"Roster_Position_{pos}"
        
        # Maximum 3 players per Premier League team
        teams = self.player_info['team_id'].unique()
        for team in teams:
            prob += pulp.lpSum([z[j] for j in self.players 
                               if player_team[j] == team]) <= self.max_per_team, \
                    f"Max_Per_Team_{team}"
        
        #Weekly Lineup and Captain Constraints
        
        for w in self.weeks:
            # Exactly 11 players in starting lineup each week
            prob += pulp.lpSum([x[(j, w)] for j in self.players]) == self.lineup_size, \
                    f"Lineup_Size_Week_{w}"
            
            # Exactly one captain each week
            prob += pulp.lpSum([y[(j, w)] for j in self.players]) == 1, \
                    f"One_Captain_Week_{w}"
            
            # Players in lineup must be in roster
            for j in self.players:
                prob += x[(j, w)] <= z[j], f"Lineup_In_Roster_{j}_Week_{w}"
            
            # Captain must be in starting lineup
            for j in self.players:
                prob += y[(j, w)] <= x[(j, w)], f"Captain_In_Lineup_{j}_Week_{w}"
            
            # Lineup position requirements (minimum counts)
            for pos, min_count in self.lineup_requirements.items():
                prob += pulp.lpSum([x[(j, w)] for j in self.players 
                                   if player_position[j] == pos]) >= min_count, \
                        f"Lineup_Position_{pos}_Week_{w}"
        
        # Solve the problem
        print("Solving optimization problem...")
        prob.solve(pulp.PULP_CBC_CMD(msg=1))
        
        # Extract results
        roster = [j for j in self.players if pulp.value(z[j]) == 1]
        
        weekly_lineups = {}
        weekly_captains = {}
        weekly_points = {}
        
        for w in self.weeks:
            lineup = [j for j in self.players if pulp.value(x[(j, w)]) == 1]
            captain = [j for j in self.players if pulp.value(y[(j, w)]) == 1]
            captain = captain[0] if captain else None
            
            # Calculate points for this week (without discount for reporting)
            week_points = sum([player_points.get((j, w), 0) for j in lineup])
            if captain:
                week_points += player_points.get((captain, w), 0)  # Captain bonus
            
            # Calculate discounted points (used in optimization)
            discount = self.discount_factor ** (w - 1)
            week_points_discounted = discount * week_points
            
            weekly_lineups[w] = lineup
            weekly_captains[w] = captain
            weekly_points[w] = week_points
        
        total_points = sum(weekly_points.values())
        total_points_discounted = sum([weekly_points[w] * (self.discount_factor ** (w - 1)) 
                                        for w in self.weeks])
        
        # Get detailed player information
        roster_details = self.player_info[self.player_info['player_id'].isin(roster)].copy()
        
        # Calculate average predicted points for roster players
        roster_avg_points = self.data[self.data['player_id'].isin(roster)].groupby('player_id')['fpl_points_pred'].mean()
        roster_details['avg_points'] = roster_details['player_id'].map(roster_avg_points)
        
        total_cost = roster_details['value'].sum()
        
        return {
            'status': pulp.LpStatus[prob.status],
            'total_points': total_points,
            'total_points_discounted': total_points_discounted,
            'avg_points_per_week': total_points / len(self.weeks),
            'discount_factor': self.discount_factor,
            'total_cost': total_cost,
            'roster': roster_details.sort_values(['position', 'avg_points'], 
                                                  ascending=[True, False]),
            'weekly_lineups': weekly_lineups,
            'weekly_captains': weekly_captains,
            'weekly_points': weekly_points
        }
    
    def print_results(self, results: Dict, show_weekly_details: bool = False):
        """
        Print the optimization results in a readable format.
        
        Parameters:
        -----------
        show_weekly_details : bool
            If True, print lineup and captain for each week (only for full season)
        """
        # Check if this is a single week or full season result
        is_single_week = 'target_week' in results
        
        print(f"\n{'='*70}")
        if is_single_week:
            print(f"WEEK {results['target_week']} OPTIMIZATION - Status: {results['status']}")
            print(f"{'='*70}")
            print(f"\nExpected Total Points: {results['total_points']:.2f}")
        else:
            print(f"SEASON OPTIMIZATION RESULTS - Status: {results['status']}")
            print(f"{'='*70}")
            print(f"\nTotal Season Points: {results['total_points']:.2f}")
            if results.get('discount_factor', 1.0) != 1.0:
                print(f"Total Discounted Points: {results['total_points_discounted']:.2f}")
                print(f"Discount Factor: {results['discount_factor']}")
            print(f"Average Points per Week: {results['avg_points_per_week']:.2f}")
        
        print(f"Total Squad Cost: £{results['total_cost']:.1f}M")
        print(f"Budget Remaining: £{self.total_budget - results['total_cost']:.1f}M")
        
        if is_single_week:
            # Single week results - show starting lineup and bench
            print(f"\n{'='*70}")
            print("STARTING LINEUP (11 players)")
            print(f"{'='*70}")
            
            lineup_df = results['roster'][results['roster']['in_lineup']].copy()
            for pos in ['GK', 'DEF', 'MID', 'FWD']:
                pos_players = lineup_df[lineup_df['position'] == pos]
                if len(pos_players) > 0:
                    print(f"\n{pos}:")
                    for _, player in pos_players.iterrows():
                        captain_mark = " (C)" if player['is_captain'] else ""
                        name = f" - {player['name']}" if 'name' in player and pd.notna(player['name']) else ""
                        print(f"  {player['player_id']}{name}{captain_mark} - "
                              f"£{player['value']:.1f}M - "
                              f"Predicted: {player['predicted_points']:.1f} pts")
            
            print(f"\n{'='*70}")
            print("BENCH (4 players)")
            print(f"{'='*70}")
            
            bench_df = results['roster'][~results['roster']['in_lineup']].copy()
            for _, player in bench_df.iterrows():
                name = f" - {player['name']}" if 'name' in player and pd.notna(player['name']) else ""
                print(f"  {player['position']}: {player['player_id']}{name} - "
                      f"£{player['value']:.1f}M - "
                      f"Predicted: {player['predicted_points']:.1f} pts")
        else:
            # Full season results - show roster
            print(f"\n{'='*70}")
            print("SELECTED ROSTER (Fixed for Season)")
            print(f"{'='*70}")
            
            for pos in ['GK', 'DEF', 'MID', 'FWD']:
                pos_players = results['roster'][results['roster']['position'] == pos]
                if len(pos_players) > 0:
                    print(f"\n{pos}:")
                    for _, player in pos_players.iterrows():
                        name = f" - {player['name']}" if 'name' in player and pd.notna(player['name']) else ""
                        print(f"  {player['player_id']}{name} - "
                              f"£{player['value']:.1f}M - "
                              f"Avg: {player['avg_points']:.2f} pts/week")
            
            if show_weekly_details:
                print(f"\n{'='*70}")
                print("WEEKLY LINEUP AND CAPTAIN SELECTIONS")
                print(f"{'='*70}")
                
                for week in sorted(results['weekly_lineups'].keys()):
                    captain = results['weekly_captains'][week]
                    points = results['weekly_points'][week]
                    print(f"\nWeek {week} - Expected Points: {points:.2f}")
                    print(f"  Captain: {captain}")
                    print(f"  Lineup: {', '.join(results['weekly_lineups'][week][:5])}...")

current_script_dir = os.path.dirname(__file__)

# Construct the path to the parent directory
parent_dir = os.path.abspath(os.path.join(current_script_dir, os.pardir))

# Construct the full path to the CSV file in the parent directory
csv_file_path = os.path.abspath(os.path.join(parent_dir, 'data/optim_features/features.csv'))

if __name__ == "__main__":
    #Read Data
    df = pd.read_csv(csv_file_path)
    
    # Create optimizer and run
    optimizer = FPLOptimizer(df, discount_factor=0.97)
    results = optimizer.optimize_full_season()
    #results = optimizer.optimize_single_week(target_week=5)

    # Print results (set show_weekly_details=True to see each week)
    optimizer.print_results(results, show_weekly_details=False)
"""
Imports and part of the data collection
"""
import pandas as pd
import os
import matplotlib.pyplot as plt
import duckdb
con = duckdb.connect("transfermarkt-datasets.duckdb", read_only=True)

def calculate_player_stats(player):
    """
    Using alternative naming convention or nicknames where applicable
    """
    aliases = {"Daniel Vivian": "Dani Vivian","Daniel Parejo": "Dani Parejo","Dani Carvajal": "Daniel Carvajal","Isaac Palazón Camacho": "Isi Palazón","José Luis García Vayá": "Pepelu","José Luis Gayà": "José Gayà","Abde Ezzalzouli": "Ez Abde","Javier Guerra": "Javi Guerra","Viktor Tsyhankov": "Viktor Tsygankov","Ezequiel Ávila": "Chimy Ávila","Karl Jakob Hein": "Karl Hein","Oliver McBurnie": "Oli McBurnie","Francisco Perez": "Fran Pérez","Ivan Jaime Pajuelo": "Iván Jaime","Unai Vencedor Paris": "Unai Vencedor","Luiz Lúcio Reis Júnior": "Luiz Júnior","Lucas Oliveira Rosa": "Lucas Rosa","Juan Cruz Armada": "Juan Cruz","Óscar Rodríguez Arnaiz": "Óscar Rodríguez","Javier Muñoz": "Javi Muñoz","Orri Steinn Óskarsson": "Orri Óskarsson","Javier Llabrés": "Javi Llabrés","Borja Sánchez Laborde": "Borja Sánchez"}
    player_name = aliases.get(player.player, player.player)



    """
    Matching player identities using playing positions that don't always match between the two sources
    """
    mapping = {
            "GK": "Goalkeeper",
            "DF": "Defender",
            "MF": "Midfield",
            "FW": "Attack"
        }
    position_overrides = {
        # Wingers and wide midfielders
        "Nico Williams": ["Attack"],
        "Nicolás Serrano": ["Attack"],
        "Ansu Fati": ["Attack"],
        "Antony": ["Attack"],
        "Takefusa Kubo": ["Attack"],
        "Carlos Vicente": ["Attack"],
        "Samuel Lino": ["Attack"],
        "Yéremy Pino": ["Attack"],
        "Luis Rioja": ["Attack"],
        "Giuliano Simeone": ["Attack"],
        "Rodrigo Riquelme": ["Attack"],
        "Abde Ezzalzouli": ["Attack"],
        "Adu Ares": ["Attack"],
        "Aingeru Olabarrieta": ["Attack"],
        "Carles Pérez": ["Attack"],
        "Peter González": ["Attack"],
        "Coba da Costa": ["Attack"],
        "Alberto Moleiro": ["Attack"],
        "Pejiño": ["Attack"],
        "Jofre": ["Attack"],
        "Pere Milla": ["Attack"],
        "Ander Barrenetxea": ["Attack"],
        "Ilias Akhomach": ["Attack"],
        "Tajon Buchanan": ["Attack"],
        "Sergi Canós": ["Attack"],
        "Álex Berenguer": ["Attack"],
        "Gonçalo Guedes": ["Attack"],
        "Dodi Lukebakio": ["Attack"],
        "Manor Solomon": ["Attack"],
        "Cyril Ngonge": ["Attack"],
        "Luca Koleosho": ["Attack"],
        "Tyrhys Dolan": ["Attack"],
        "Raúl Moro": ["Attack"],
        "Kike Barja": ["Attack"],
        "Tete Morente": ["Attack"],
        "José Luis Morales": ["Attack"],
        "Isaac Palazón Camacho": ["Attack"],
        "Juanmi": ["Attack"],
        "Germán Valera": ["Attack"],
        "Francisco Perez": ["Attack"],
        "Valery Fernández": ["Attack"],
        "Abde Rebbach": ["Attack"],

        # Full-backs and wing-backs
        "Sergio Carreira": ["Defender"],
        "Juan Bernat": ["Defender"],
        "Alex Sola": ["Defender"],
        "Óscar Mingueza": ["Defender"],
        "Javi Rueda": ["Defender"],
        "Hugo Álvarez": ["Defender"],
        "Aitor Ruibal": ["Defender", "Attack"],

        # Other position inconsistencies
        "Axel Witsel": ["Midfield"],
        "Jailson Siqueira": ["Midfield"],
        "Carlos Benavídez": ["Midfield"],
        "Randy Nteka": ["Midfield"],
        "Ramón Terrats": ["Midfield"],
        "Nabil Aberdin": ["Defender"]
    }
    positions = []
    if pd.isna(player["pos"]):
        positions = []
    else:
        positions = [
            mapping[p.strip()]
        for p in player["pos"].split(",")
        if p.strip() in mapping
    ]
    positions.extend(position_overrides.get(player.player, []))

    """
    Historical valuation retrieval query
    """
    query = """
        SELECT
            p.player_id,
            p.name,
            p.position,
            p.date_of_birth,
            date_diff(
                'year',
                p.date_of_birth,
                CAST(v.date AS DATE)
            ) AS player_age,
            v.date,
            v.market_value_in_eur
        FROM players p
        JOIN player_valuations v USING (player_id)
        WHERE strip_accents(p.name) ILIKE strip_accents(?)
          AND (? IS NULL OR ABS(player_age - ?) <= 1)
          AND (len(?) = 0 OR list_contains(?, p.position))
          AND v.date <= CAST(? AS DATE)
          AND v.date >= CAST(? AS DATE) - INTERVAL '1 year'
        ORDER BY v.date DESC
        LIMIT 1;
    """
    """
    Handling age and time of valuation
    """
    start_year = int(player["season_label"].split("/")[0])
    player_age = player.get("fifa_age")
    if pd.isna(player_age):
        player_age = player.get("age")
    if pd.isna(player_age):
        player_age = None
    else:
        player_age = int(player_age)
    values = con.execute(
        query,
        [f"%{player_name}%", player_age, player_age, positions, positions, f"{start_year}-07-01", f"{start_year}-07-01"]
    ).df()

    return {
        "goals": player.get("ss_goals"),
        "assists": player.get("ss_assists"),
        "shots": player.get("ss_totalShots"),
        "xG": player.get("ss_expectedGoals"),
        "xA": player.get("ss_expectedAssists"),

        "successful_passes": player.get("ss_accuratePasses"),
        "pass_accuracy": player.get("ss_accuratePassesPercentage"),
        "key_passes": player.get("ss_keyPasses"),
        "successful_crosses": player.get("ss_accurateCrosses"),
        "successful_long_balls": player.get("ss_accurateLongBalls"),

        "successful_dribbles": player.get("ss_successfulDribbles"),
        "dribble_success_rate": player.get(
            "ss_successfulDribblesPercentage"
        ),
        "dispossessions": player.get("ss_dispossessed"),
        "touches": player.get("ss_touches"),

        "tackles": player.get("ss_tackles"),
        "tackle_success_rate": player.get("ss_tacklesWonPercentage"),
        "interceptions": player.get("ss_interceptions"),
        "blocks": player.get("ss_blockedShots"),
        "clearances": player.get("ss_clearances"),
        "ball_recoveries": player.get("ss_ballRecovery"),
        "dribbled_past": player.get("ss_dribbledPast"),

        "duels_won": player.get("ss_totalDuelsWon"),
        "duel_success_rate": player.get("ss_totalDuelsWonPercentage"),
        "aerial_duels_won": player.get("ss_aerialDuelsWon"),
        "ground_duels_won": player.get("ss_groundDuelsWon"),

        "possession_won_attacking_third": player.get( "ss_possessionWonAttThird"),

        "fouls_committed": player.get("ss_fouls"),
        "fouls_won": player.get("ss_wasFouled"),
        "yellow_cards": player.get("ss_yellowCards"),
        "red_cards": player.get("ss_redCards"),

        "saves": player.get("ss_saves"),
        "clean_sheets": player.get("ss_cleanSheet"),
        "goals_conceded": player.get("ss_goalsConceded"),

        "errors_leading_to_shot": player.get("ss_errorLeadToShot"),
        "errors_leading_to_goal": player.get("ss_errorLeadToGoal"),

        "value":values["market_value_in_eur"].iloc[0] if not values.empty else None
    }

def generate_season_csv(data, competition, season_name, output_file):
    season_players = data[ (data["league"] == competition) & (data["season_label"] == season_name)]
    if season_players.empty:
        return None
    player_rows = []
    for _, player in season_players.iterrows():
        stats = calculate_player_stats(player)
        minutes = player.get("ss_minutesPlayed")
        if pd.isna(minutes):
            minutes = player.get("nineties", float("nan")) * 90
        player_rows.append({
            "player": player["player"],
            "position": player["pos"],
            "team": player["team"],
            "age": player["age"],
            "competition": competition,
            "season": season_name,
            "minutes_played": minutes,
            **stats
        })
    df = pd.DataFrame(player_rows)

    stat_columns = list(calculate_player_stats(season_players.iloc[0]).keys())
    df["minutes_played"] = pd.to_numeric(df["minutes_played"],errors="coerce")
    minutes = df["minutes_played"].where(df["minutes_played"] > 0)
    for column in stat_columns:
        df[column] = pd.to_numeric(df[column],errors="coerce")
        if "rate" in column or "accuracy" in column or "value" in column:
            continue
        df[column + "_per90"] = (df[column] * 90 / minutes).round(4)
    df.to_csv(output_file,index=False,encoding="utf-8-sig")
    #print(f"Saved {len(df)} players to {output_file}")
    return df



# Main program
if __name__ == "__main__":
    url = (
        "https://raw.githubusercontent.com/"
        "m-mahadi/top5-football-dataset/"
        "master/data/master/player_seasons.csv"
    )
    filename = "player_seasons.csv"

    if os.path.exists(filename):
        data = pd.read_csv(filename, low_memory=False)
    else:
        data = pd.read_csv(url, low_memory=False)
        data.to_csv(filename,index=False,encoding="utf-8-sig")


    competitions = data["league"].dropna().unique()
    seasons = data["season_label"].dropna().unique()
    all_dfs={}
    for competition in competitions:
        if "ESP" in competition:
            for season in seasons:
                if all_dfs.get(season, [])==[]:
                    all_dfs[season] = []
                #print("\nCompetition:", competition)
                #print("Season:", season)
                output_file = (str(competition).replace(" ", "_")+ "_"+ str(season).replace("/", "_") + ".csv")
                df = generate_season_csv(data=data,competition=competition,season_name=season,output_file=output_file)
                if df is not None:
                    all_dfs[season].append(df)
    for season in all_dfs:
        all_dfs[season] = pd.concat(all_dfs[season],ignore_index=True)
    print(all_dfs["2024/25"].head())
    print(all_dfs["2025/26"].head())

    for season in all_dfs:
        df_clean = all_dfs[season].copy()
        performance_columns = [col for col in df_clean.columns if "per90" in col]
        df_clean = all_dfs[season].dropna(
            subset=["value"]
        ).dropna(
            subset=performance_columns,
            how="all"
        )
        filename = f"cleaned_{season.replace('/', '_')}.csv"

        df_clean.to_csv(
            filename,
            index=False,
            encoding="utf-8-sig"
        )

        print("Season:", season)
        print("Before cleaning:", len(all_dfs[season]))
        print("After cleaning:", len(df_clean))
        print("Removed:", len(all_dfs[season]) - len(df_clean))

    cleaned_dfs = {}

    for season in all_dfs:
        filename = f"cleaned_{season.replace('/', '_')}.csv"
        cleaned_dfs[season] = pd.read_csv(filename)
    for season, df in cleaned_dfs.items():
        data2 = df[[col for col in df.columns
                    if col.endswith("_per90")]]
        data2.plot.box(
            subplots=True,
            layout=(8, 4),
            figsize=(20, 24),
            sharey=False,
            sharex=False
        )
        plt.suptitle("Performance Outliers - " + season)
        plt.tight_layout()
        plt.show()








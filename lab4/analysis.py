import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


def run_analysis(csv_path: str) -> None:
    df = pd.read_csv(csv_path)

    required_cols = ["title", "budget", "revenue", "vote_average", "runtime"]
    df = df[required_cols].copy()

    df = df.dropna()
    df = df[(df["budget"] > 10_000) & (df["revenue"] > 10_000) & (df["runtime"] > 30)]
    df = df.drop_duplicates(subset=["title"])

    df["roi"] = (df["revenue"] - df["budget"]) / df["budget"]
    df["log_budget"] = np.log10(df["budget"])
    df["log_revenue"] = np.log10(df["revenue"])

    ratings = df["vote_average"].to_numpy()
    print(f"Объём очищенной выборки: {len(df)}")
    print(f"Средний рейтинг: {np.mean(ratings):.3f}, медиана: {np.median(ratings):.3f}")
    print(f"Стандартное отклонение рейтинга: {np.std(ratings, ddof=1):.3f}")

    r_pearson, p_pearson = stats.pearsonr(df["log_budget"], df["vote_average"])
    rho_spearman, p_spearman = stats.spearmanr(df["budget"], df["vote_average"])

    print(f"Пирсон (log_budget vs rating): r = {r_pearson:.4f}, p-value = {p_pearson:.4e}")
    print(f"Спирмен (budget vs rating): rho = {rho_spearman:.4f}, p-value = {p_spearman:.4e}")

    if p_pearson < 0.05:
        print("Вывод: отвергаем H0 — связь статистически значима.")
    else:
        print("Вывод: оснований отвергнуть H0 нет.")

    fig, axes = plt.subplots(2, 2, figsize=(12, 9))

    axes[0, 0].hist(df["vote_average"], bins=25, color="#2b5c8f", edgecolor="black")
    axes[0, 0].set_title("Распределение оценок фильмов")
    axes[0, 0].set_xlabel("Рейтинг")
    axes[0, 0].set_ylabel("Количество фильмов")

    axes[0, 1].scatter(df["log_budget"], df["log_revenue"], alpha=0.35, color="#1f77b4")
    axes[0, 1].set_title("Зависимость логарифма сборов от логарифма бюджета")
    axes[0, 1].set_xlabel("log10(Budget)")
    axes[0, 1].set_ylabel("log10(Revenue)")

    axes[1, 0].scatter(df["log_budget"], df["vote_average"], alpha=0.35, color="#d95f02")
    axes[1, 0].set_title("Бюджет vs Рейтинг зрителей")
    axes[1, 0].set_xlabel("log10(Budget)")
    axes[1, 0].set_ylabel("Рейтинг")

    axes[1, 1].boxplot(df["runtime"], vert=True)
    axes[1, 1].set_title("Диаграмма размаха длительности фильмов")
    axes[1, 1].set_ylabel("Длительность (мин)")

    plt.tight_layout()
    plt.savefig("movies_analysis.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    run_analysis("tmdb_5000_movies.csv")


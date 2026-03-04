import warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from xgboost import XGBRegressor

from skforecast.stats import Arima
from skforecast.recursive import ForecasterRecursive, ForecasterStats
from skforecast.model_selection import (
    backtesting_forecaster,
    backtesting_stats,
    random_search_forecaster,
    TimeSeriesFold,
)

# ── Palette ────────────────────────────────────────────────────────────────────
COLORS = {
    "xgboost": "#E07B39",
    "arima":   "#4A90D9",
    "hist":    "#2C2C2C",
    "ci":      0.18,       # alpha for confidence band
    "grid":    "#E8E8E8",
    "bg":      "#FAFAFA",
}


class TimeModelHub:
    def __init__(self, data: pd.Series, steps: int = 18, lags: int = 24):
        """
        data  : pd.Series com DatetimeIndex e frequência definida.
        steps : horizonte de previsão.
        lags  : número de lags para o XGBoost.
        """
        self.data = data
        self.steps = steps
        self.lags = lags
        self.initial_train_size = int(len(data) * 0.7)

        # Armazena resultados para o plot final
        self._results: dict[str, dict] = {}
        self._backtest_preds: dict[str, pd.DataFrame] = {}

    # ── helpers ────────────────────────────────────────────────────────────────

    def _make_cv(self, refit: bool = True) -> TimeSeriesFold:
        return TimeSeriesFold(
            steps=self.steps,
            initial_train_size=self.initial_train_size,
            refit=refit,
        )

    def _get_forecaster(self, model_type: str):
        if model_type == "xgboost":
            return ForecasterRecursive(
                estimator=XGBRegressor(n_jobs=-1, random_state=42),
                lags=self.lags,
            )
        elif model_type == "arima":
            return ForecasterStats(
                estimator=Arima(
                    order=None,           # AutoARIMA
                    seasonal_order=None,
                    m=12,                 # ajuste para sua frequência
                    ic="aicc",
                    stepwise=True,
                    trace=False,
                )
            )
        else:
            raise ValueError(f"model_type '{model_type}' não suportado. Use 'xgboost' ou 'arima'.")

    # ── pipeline principal ────────────────────────────────────────────────────

    def run_pipeline(self, model_type: str, tune: bool = False) -> dict:
        forecaster = self._get_forecaster(model_type)

        # Tuning (apenas XGBoost)
        if tune and model_type == "xgboost":
            param_distributions = {
                "n_estimators": [100, 300, 500],
                "max_depth": [3, 5, 7],
                "learning_rate": [0.01, 0.05, 0.1],
                "subsample": [0.8, 1.0],
                "colsample_bytree": [0.8, 1.0],
            }
            lags_grid = [self.lags, int(self.lags * 1.5)]
            cv_search = self._make_cv(refit=False)

            random_search_forecaster(
                forecaster=forecaster,
                y=self.data,
                cv=cv_search,
                param_distributions=param_distributions,
                lags_grid=lags_grid,
                metric="mean_absolute_error",
                n_iter=10,
                random_state=42,
                return_best=True,
                verbose=False,
                suppress_warnings=True,
            )

        # Backtesting — ForecasterStats usa função própria
        cv_backtest = self._make_cv(refit=True)

        if model_type == "arima":
            metric_df, backtest_preds = backtesting_stats(
                forecaster=forecaster,
                y=self.data,
                cv=cv_backtest,
                metric=["mean_absolute_error", "mean_absolute_percentage_error"],
                verbose=False,
                suppress_warnings=True,
            )
        else:
            metric_df, backtest_preds = backtesting_forecaster(
                forecaster=forecaster,
                y=self.data,
                cv=cv_backtest,
                metric=["mean_absolute_error", "mean_absolute_percentage_error"],
                verbose=False,
                suppress_warnings=True,
            )

        mae  = round(float(metric_df["mean_absolute_error"].iloc[0]), 4)
        mape = round(float(metric_df["mean_absolute_percentage_error"].iloc[0]), 4)

        # Fit final
        if not tune or model_type != "xgboost":
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                forecaster.fit(y=self.data)

        # Previsão futura com intervalo
        if model_type == "arima":
            # ForecasterStats usa alpha (não n_boot); alpha=0.10 → IC 90%
            predictions = forecaster.predict_interval(
                steps=self.steps,
                alpha=0.10,
            )
        else:
            predictions = forecaster.predict_interval(
                steps=self.steps,
                interval=[5, 95],
                n_boot=250,
            )

        # ForecasterStats retorna colunas "lower_bound"/"upper_bound"
        # ForecasterRecursive com interval=[5,95] também retorna "lower_bound"/"upper_bound"
        # — mas normalizamos por segurança
        lower_col = "lower_bound" if "lower_bound" in predictions.columns else predictions.columns[1]
        upper_col = "upper_bound" if "upper_bound" in predictions.columns else predictions.columns[2]

        result = {
            "modelo": model_type,
            "mae_teste": mae,
            "mape_teste": mape,
            "prediction_x_steps_ahead": predictions["pred"].tolist(),
            "lower_ci": predictions[lower_col].tolist(),
            "upper_ci": predictions[upper_col].tolist(),
            "_predictions_df": predictions,
            "_lower_col": lower_col,
            "_upper_col": upper_col,
        }

        # Guarda para o plot
        self._results[model_type] = result
        self._backtest_preds[model_type] = backtest_preds

        return result

    # ── plot ──────────────────────────────────────────────────────────────────

    def plot(self, last_n: int = 60, save_path: str | None = None) -> None:
        """
        Gera figura com 3 painéis:
          1. Série histórica + previsão futura de todos os modelos (com IC)
          2. Backtesting — previsto vs real por modelo
          3. Comparação de MAE e MAPE entre modelos
        """
        if not self._results:
            raise RuntimeError("Execute run_pipeline() antes de chamar plot().")

        models = list(self._results.keys())
        n_models = len(models)

        # ── layout ─────────────────────────────────────────────────────────────
        fig = plt.figure(figsize=(16, 14), facecolor=COLORS["bg"])
        gs  = gridspec.GridSpec(
            3, n_models,
            figure=fig,
            hspace=0.48,
            wspace=0.32,
            top=0.93, bottom=0.06,
            left=0.07, right=0.97,
        )

        # ── painel 1 — série histórica + previsão futura (largura total) ───────
        ax_full = fig.add_subplot(gs[0, :])
        self._plot_forecast_panel(ax_full, last_n)

        # ── painel 2 — backtesting por modelo ──────────────────────────────────
        for col, m in enumerate(models):
            ax_bt = fig.add_subplot(gs[1, col])
            self._plot_backtest_panel(ax_bt, m, last_n)

        # ── painel 3 — comparação de métricas ──────────────────────────────────
        ax_mae  = fig.add_subplot(gs[2, 0])
        ax_mape = fig.add_subplot(gs[2, -1])
        self._plot_metrics_panel(ax_mae, ax_mape, models)

        # Título geral
        fig.suptitle(
            "TimeModelHub — Forecasting Report",
            fontsize=15, fontweight="bold",
            color="#1A1A1A", y=0.975,
        )

        plt.savefig(save_path, dpi=150, bbox_inches="tight") if save_path else plt.show()
        plt.close(fig)

    # ── sub-plots ─────────────────────────────────────────────────────────────

    def _style_ax(self, ax, title: str) -> None:
        ax.set_facecolor(COLORS["bg"])
        ax.set_title(title, fontsize=10, fontweight="bold",
                     color="#1A1A1A", pad=8)
        ax.tick_params(colors="#555555", labelsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(COLORS["grid"])
        ax.yaxis.grid(True, color=COLORS["grid"], linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)

    def _build_future_index(self, predictions_df: pd.DataFrame) -> pd.Index:
        """Reconstrói o índice futuro a partir do último ponto da série."""
        last_idx = self.data.index[-1]
        freq = self.data.index.freq or pd.infer_freq(self.data.index)
        return pd.date_range(start=last_idx, periods=self.steps + 1, freq=freq)[1:]

    def _plot_forecast_panel(self, ax, last_n: int) -> None:
        self._style_ax(ax, "Série Histórica + Previsão Futura")

        # Histórico
        hist = self.data.iloc[-last_n:]
        ax.plot(hist.index, hist.values,
                color=COLORS["hist"], linewidth=1.6,
                label="Histórico", zorder=3)

        # Cada modelo
        for m in self._results:
            res   = self._results[m]
            pred_df = res["_predictions_df"]
            color = COLORS.get(m, "#888")

            fut_idx = self._build_future_index(pred_df)
            pred_vals  = np.array(res["prediction_x_steps_ahead"])
            lower_vals = np.array(res["lower_ci"])
            upper_vals = np.array(res["upper_ci"])

            ax.plot(fut_idx, pred_vals,
                    color=color, linewidth=2, linestyle="--",
                    label=f"{m.upper()} (previsão)", zorder=4)
            ax.fill_between(fut_idx, lower_vals, upper_vals,
                            color=color, alpha=COLORS["ci"],
                            label=f"{m.upper()} IC 90%", zorder=2)

        # Linha vertical separando histórico de futuro
        ax.axvline(self.data.index[-1],
                   color="#AAAAAA", linewidth=1, linestyle=":", zorder=1)

        ax.legend(fontsize=8, framealpha=0.5, loc="upper left")
        ax.set_ylabel("Valor", fontsize=8)

    def _plot_backtest_panel(self, ax, model_type: str, last_n: int) -> None:
        color = COLORS.get(model_type, "#888")
        mae   = self._results[model_type]["mae_teste"]
        mape  = self._results[model_type]["mape_teste"]

        self._style_ax(
            ax,
            f"Backtesting — {model_type.upper()}\n"
            f"MAE {mae:,.4f}  |  MAPE {mape:.2%}"
        )

        # Real
        real = self.data.iloc[-last_n:]
        ax.plot(real.index, real.values,
                color=COLORS["hist"], linewidth=1.4,
                label="Real", zorder=3)

        # Previsto no backtest
        bt = self._backtest_preds[model_type]
        if "pred" in bt.columns:
            bt_slice = bt["pred"].iloc[-last_n:]
            ax.plot(bt_slice.index, bt_slice.values,
                    color=color, linewidth=1.4, linestyle="--",
                    label="Backtesting", alpha=0.9, zorder=4)

        ax.legend(fontsize=7, framealpha=0.5)
        ax.set_ylabel("Valor", fontsize=8)

    def _plot_metrics_panel(self, ax_mae, ax_mape, models: list) -> None:
        maes  = [self._results[m]["mae_teste"]  for m in models]
        mapes = [self._results[m]["mape_teste"] for m in models]
        colors = [COLORS.get(m, "#888") for m in models]
        labels = [m.upper() for m in models]

        for ax, values, title, fmt in [
            (ax_mae,  maes,  "MAE por Modelo",  "{:.4f}"),
            (ax_mape, mapes, "MAPE por Modelo", "{:.2%}"),
        ]:
            self._style_ax(ax, title)
            bars = ax.bar(labels, values, color=colors,
                          width=0.5, zorder=3, edgecolor="white", linewidth=0.8)
            for bar, val in zip(bars, values):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() * 1.02,
                    fmt.format(val),
                    ha="center", va="bottom",
                    fontsize=9, fontweight="bold", color="#1A1A1A",
                )
            ax.set_ylim(0, max(values) * 1.25)
            ax.set_ylabel(title.split()[0], fontsize=8)


# ── Execução ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    df = pd.read_csv("compilado_inicial.csv", index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df['mes_obito'])
    df.index.freq = pd.infer_freq(df.index)

    # Ajuste o nome da coluna alvo
    serie = df.iloc[:, 0].dropna()

    hub = TimeModelHub(data=serie, steps=18, lags=24)

    resultado_xgb   = hub.run_pipeline("xgboost", tune=True)
    resultado_arima = hub.run_pipeline("arima",   tune=False)

    print(resultado_xgb)
    print(resultado_arima)

    # Gera e exibe o plot (passe save_path="report.png" para salvar)
    hub.plot(last_n=60)
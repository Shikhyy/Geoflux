from __future__ import annotations

import zipfile

import pandas as pd
import pytest
from geoflux_engine.nse_import import (
    adjust_prices,
    ordered,
    prices_from_export,
    series_from_export,
    session_date,
)


def test_udiff_zip_selects_only_tcs_equity(tmp_path):
    csv = (
        "TradDt,TckrSymb,SctySrs,ISIN,Src,Sgmt,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol\n"
        "2024-01-01,TCS,EQ,INE467B01029,NSE,CM,100,110,90,105,1000\n"
        "2024-01-01,TCS,BE,OTHER,NSE,CM,1,2,1,2,1\n"
    )
    archive = tmp_path / "test.zip"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("test.csv", csv)
    result = prices_from_export(archive)
    assert len(result) == 1
    assert result.iloc[0]["close"] == 105
    assert result.iloc[0]["volume"] == 1000


def test_reject_wrong_identity_and_nonfinite(tmp_path):
    path = tmp_path / "test.csv"
    header = "TradDt,TckrSymb,SctySrs,ISIN,Src,Sgmt,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol\n"
    path.write_text(header + "2024-01-01,TCS,EQ,WRONG,NSE,CM,1,2,1,2,10\n")
    with pytest.raises(ValueError, match="ISIN"):
        prices_from_export(path)
    path.write_text(header + "2024-01-01,TCS,EQ,INE467B01029,NSE,CM,inf,2,1,2,10\n")
    with pytest.raises(ValueError, match="numeric"):
        prices_from_export(path)


def test_tri_does_not_accept_price_index(tmp_path):
    path = tmp_path / "test.csv"
    path.write_text("Date,IndexName,Close\n01-Jan-2024,NIFTY 50,100\n")
    with pytest.raises(ValueError, match="Total Returns"):
        series_from_export(path, "tri")
    assert session_date("01-Jan-2024") == "2024-01-01"
    with pytest.raises(ValueError):
        session_date("01/02/2024")


def test_tri_accepts_official_display_label_variant(tmp_path):
    path = tmp_path / "tri.csv"
    path.write_text("Index Name,Date,Total Returns Index\nNIFTY 50,02-Jan-2024,21000.5\n")
    result = series_from_export(path, "tri")
    assert result.to_dict("records") == [{"date": "2024-01-02", "tri_close": 21000.5}]


def test_adjustment_preserves_dividend_share_basis():
    prices = pd.DataFrame(
        {
            "date": ["2024-01-01", "2024-01-02"],
            "open": [100.0, 50.0],
            "high": [100.0, 50.0],
            "low": [100.0, 50.0],
            "close": [100.0, 50.0],
            "volume": [100, 200],
        }
    )
    actions = pd.DataFrame(
        {
            "ex_date": ["2024-01-02"],
            "action_type": ["bonus"],
            "ratio": ["2"],
            "source_ref": ["synthetic test"],
        }
    )
    dividends = pd.DataFrame(
        {
            "ex_date": ["2024-01-01"],
            "cash_per_share": ["4"],
            "currency": ["INR"],
            "source_ref": ["synthetic test"],
        }
    )
    adjusted, cash = adjust_prices(prices, actions, dividends)
    assert adjusted.close.tolist() == [50, 50]
    assert adjusted.volume.tolist() == [200, 200]
    assert cash.cash_per_adjusted_share.tolist() == [2]


def test_duplicate_sessions_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        ordered(pd.DataFrame({"date": ["2024-01-01", "2024-01-01"]}), "date")


def test_legacy_bhavcopy_volume_header(tmp_path):
    path = tmp_path / "legacy.csv"
    path.write_text(
        "TIMESTAMP,SYMBOL,SERIES,ISIN,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
        "01-JAN-2024,TCS,EQ,INE467B01029,100,110,90,105,123\n"
    )
    assert prices_from_export(path).iloc[0]["volume"] == 123


def test_import_requires_operator_authorization(tmp_path):
    from geoflux_engine.nse_import import import_history

    metadata = tmp_path / "metadata.json"
    metadata.write_text('{"data_mode":"historical","authorized_historical":false}')
    with pytest.raises(ValueError, match="attest"):
        import_history({}, metadata, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_yahoo_candidate_cannot_be_attested_as_competition_data_without_permission(tmp_path):
    import json

    from geoflux_engine.nse_import import import_history

    metadata = tmp_path / "metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "data_mode": "historical",
                "authorized_historical": True,
                "corporate_actions_complete": True,
                "corporate_actions_reconciled": True,
                "corporate_action_reconciliation_evidence": "test evidence ref",
                "rights_status": "unknown",
                "competition_submission_permitted": False,
                "dividend_basis": "ex_date_post_action_raw_share",
                "sources": {"prices": {"source_url": "https://finance.yahoo.com/quote/TCS.NS"}},
            }
        )
    )
    with pytest.raises(ValueError, match="Yahoo candidate files affect prices"):
        import_history({}, metadata, tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_import_rejects_unreconciled_action_attestation(tmp_path):
    import json

    from geoflux_engine.nse_import import import_history

    metadata = tmp_path / "metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "data_mode": "historical",
                "authorized_historical": True,
                "corporate_actions_complete": True,
                "corporate_actions_reconciled": False,
                "rights_status": "official_authorized",
                "competition_submission_permitted": True,
                "dividend_basis": "ex_date_post_action_raw_share",
            }
        )
    )
    with pytest.raises(ValueError, match="reconciled against independent evidence"):
        import_history({}, metadata, tmp_path / "output")

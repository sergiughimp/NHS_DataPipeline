from __future__ import annotations

import pandas as pd
from nhs_processing import DataProcessingPipeline


def test_requires_run_before_processed():
    pipe = DataProcessingPipeline()
    pipe._raw_df = pd.DataFrame({"period": ["JANUARY-2025"], "x": [1]})
    pipe.configure_default_nhs_preprocessing()
    pipe.run()
    out = pipe.get_processed_df()
    assert len(out) == 1
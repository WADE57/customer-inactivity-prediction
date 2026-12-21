from customer_inactivity.viz.make_figures import main

EXPECTED = ["calibration.png", "coefficients.png", "pr_auc.png", "robustesse.png"]


def test_figures_are_generated_from_committed_metrics(tmp_path):
    main(out=tmp_path)
    for name in EXPECTED:
        assert (tmp_path / name).stat().st_size > 10_000, name

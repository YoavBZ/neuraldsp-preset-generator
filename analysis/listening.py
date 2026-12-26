"""Audio-only loss-profile predictions, kept separate from listener judgments.

Input records explicitly name the bare guitar, target, processing and target group.
No backing removal, level correction, target inference, or preset penalty is invented.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

from . import io
from .compare import PROFILE_PATH, PROFILE_PATHS, Objectives, compare, load_profile, scalar
from .fingerprint import fingerprint


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def implementation_hashes():
    directory = Path(__file__).parent
    return {name: sha256(directory / name) for name in
            ("listening.py", "compare.py", "fingerprint.py", "features.py", "io.py", "loss_profiles.json")}


def verified_fresh_render(source: dict, audio_spec: dict) -> bool:
    """Check our render record's file bindings; it is not remote attestation."""
    binding = source.get("render_record")
    if binding is None:
        return False
    if source.get("process_policy") != "fresh":
        raise ValueError("render provenance declaration conflicts with its fresh-process record")
    pack_id = source.get("pack", "morgan")
    # "toneking" stays for records made on the original Tone King, before 0.7.131.
    if pack_id not in ("morgan", "toneking", "toneking_x"):
        raise ValueError(f"unknown pack in fresh render provenance: {pack_id!r}")
    import json
    record_path = Path(binding["path"]).expanduser().resolve()
    if sha256(record_path) != binding.get("sha256"):
        raise ValueError("fresh render record hash changed")
    proof = json.loads(record_path.read_text())
    if (proof.get("schema") != "listening-fresh-render-v1" or
            proof.get("pack") != pack_id or
            proof.get("amp_model") != source.get("amp_model") or
            proof.get("process_policy") != "fresh" or
            "process=fresh" not in proof.get("renderer", {}).get("quality_mode", "") or
            Path(proof.get("audio", {}).get("path", "")).expanduser().resolve() !=
            Path(audio_spec["path"]).expanduser().resolve() or
            proof.get("audio", {}).get("sha256") != audio_spec.get("sha256") or
            sha256(audio_spec["path"]) != audio_spec.get("sha256")):
        raise ValueError("fresh render record does not prove exact audio and renderer policy")
    if pack_id == "toneking":
        from match.renderer_preset import (
            AudioUnitError, complete_toneking_state, toneking_channel)
        preset = proof.get("preset") or {}
        preflight = proof.get("state_preflight") or {}
        di = proof.get("di") or {}
        di_path = Path(di.get("path", "")).expanduser().resolve()
        preset_path = Path(preset.get("path", "")).expanduser().resolve()
        preset_sha = preset.get("sha256")
        if (proof.get("state_source") != "exact_preset_blob" or
                not preset_path.is_file() or sha256(preset_path) != preset_sha or
                preflight.get("schema") != "toneking-state-preflight-v1" or
                preflight.get("source_sha256") != preset_sha or
                not isinstance(preflight.get("retained_sha256"), str) or
                len(preflight["retained_sha256"]) != 64 or
                any(char not in "0123456789abcdef" for char in preflight["retained_sha256"]) or
                not di_path.is_file() or sha256(di_path) != di.get("sha256") or
                not proof["renderer"].get("renderer_build", "").startswith(
                    "audio-unit-preset-renderer-") or
                f"state_template_sha256={preset_sha}" not in
                proof["renderer"]["quality_mode"].split(";")):
            raise ValueError("Tone King render record does not prove the exact preset state")
        try:
            preset_blob = preset_path.read_bytes()
            actual_channel = toneking_channel(preset_blob)
            valued, valueless = complete_toneking_state(preset_blob)
        except (AudioUnitError, ValueError) as error:
            raise ValueError("Tone King render record does not contain a valid preset") from error
        if actual_channel != proof.get("amp_model"):
            raise ValueError("Tone King render record channel differs from its preset")
        if (preflight.get("compared_valued_controls") != valued or
                preflight.get("compared_valueless_controls") != valueless):
            raise ValueError("Tone King render record preflight does not match its preset")
    return True


def verified_fresh_ac20(source: dict, audio_spec: dict) -> bool:
    return source.get("amp_model") == "AC20" and verified_fresh_render(source, audio_spec)


def _audio(spec):
    """Load exactly the declared source region, with explicit playback transforms."""
    path = Path(spec["path"]).expanduser().resolve()
    digest = sha256(path)
    if spec.get("sha256") != digest:
        raise ValueError(f"audio hash missing or changed: {path}")
    audio = io.load(path)
    start_s = float(spec.get("start_s", 0))
    duration_s = spec.get("duration_s")
    if duration_s is not None and (not math.isfinite(float(duration_s)) or float(duration_s) <= 0):
        raise ValueError("duration must be finite and positive")
    gain_db = float(spec.get("gain_db", 0))
    if not math.isfinite(start_s) or start_s < 0 or not math.isfinite(gain_db):
        raise ValueError("start and gain must be finite; start must be nonnegative")
    start = round(start_s * audio.sample_rate)
    frames = audio.frames - start if duration_s is None else round(float(duration_s) * audio.sample_rate)
    if frames < .4 * audio.sample_rate or start + frames > audio.frames:
        raise ValueError("audio region is too short or extends past the source")
    samples = audio.samples[start:start + frames]
    if spec.get("mono", False):
        samples = samples.mean(axis=1)
    elif spec.get("promote_stereo", False) and samples.shape[1] == 1:
        import numpy as np
        samples = np.repeat(samples, 2, axis=1)
    audio = io.from_samples(samples * 10 ** (gain_db / 20), audio.sample_rate)
    import numpy as np
    if not np.isfinite(audio.samples).all() or io.loudness_lufs(audio) is None:
        raise ValueError("audio region is non-finite or has no measurable loudness")
    return audio


def common_term_sensitivity(scoring: dict) -> dict:
    """Compare frozen A/B terms on shared coverage, strictly as a diagnostic.

    A missing term may itself be evidence of a different sound. Dropping it is
    therefore *not* a corrected objective, a new prediction for agreement, or
    a reason to relabel an inconclusive comparison. No audio is rescored here.
    """
    if scoring.get("schema") != "listening-objective-v1":
        raise ValueError("a frozen listening-objective-v1 score is required")
    if scoring.get("profile") != "unpaired-v1":
        raise ValueError("frozen listening scores must use unpaired-v1")
    if scoring.get("profile_sha256") != sha256(PROFILE_PATH):
        raise ValueError("the frozen score's loss profile differs from the current profile")
    alternatives = scoring.get("alternatives") or {}
    if set(alternatives) != {"A", "B"}:
        raise ValueError("frozen scores for both A and B are required")
    if any(alternatives[label].get("objectives", {}).get("profile") != scoring["profile"]
           for label in ("A", "B")):
        raise ValueError("frozen alternatives disagree with the listening loss profile")
    weights = load_profile(scoring["profile"])["weights"]
    detail = {label: alternatives[label]["objectives"]["detail"]
              for label in ("A", "B")}
    shared, omitted = {}, {"A": {}, "B": {}}
    totals = {"A": 0.0, "B": 0.0}
    used_weight = 0.0
    for dimension, weight in weights.items():
        weight = float(weight)
        if dimension == "level" or weight <= 0:
            continue
        terms = {label: detail[label].get(dimension, {}) for label in ("A", "B")}
        common = sorted(set(terms["A"]) & set(terms["B"]))
        for label in ("A", "B"):
            missing = sorted(set(terms[label]) - set(common))
            if missing:
                omitted[label][dimension] = missing
        if not common:
            continue
        shared[dimension] = common
        for label in ("A", "B"):
            values = [float(terms[label][term]) for term in common]
            if not all(math.isfinite(value) for value in values):
                raise ValueError("frozen objective terms must be finite")
            totals[label] += weight * (sum(values) / len(values))
        used_weight += weight
    if used_weight:
        distances = {label: totals[label] / used_weight for label in ("A", "B")}
        gap = distances["B"] - distances["A"]
        prediction = ("indistinguishable" if math.isclose(gap, 0.0, rel_tol=0,
                                                          abs_tol=1e-9)
                      else "A" if gap > 0 else "B")
    else:
        distances, gap, prediction = {"A": None, "B": None}, None, None
    return {
        "schema": "listening-common-terms-v1",
        "status": "available" if used_weight else "no_common_weighted_terms",
        "use_for_agreement": False,
        "basis": "frozen per-term scores only; no audio rescore or change to the primary objective",
        "shared_terms": shared,
        "excluded_terms": omitted,
        "distances": distances,
        "distance_B_minus_A": gap,
        "prediction": prediction,
    }


def _match_prediction(target, alternatives: dict, profile: str) -> dict:
    """A separate audio-only prediction under a named matching profile.

    The caller decides whether this was frozen before listening. Historical
    audits must not acquire a post-hoc prediction by calling this implicitly.
    """
    version = profile.removeprefix("unpaired-")
    if profile not in ("unpaired-v2", "unpaired-v3"):
        raise ValueError(f"unsupported listening match profile: {profile}")
    weights = load_profile(profile)["weights"]
    scores = {}
    for label in ("A", "B"):
        objectives = compare(target, alternatives[label], profile=profile)
        without_level = Objectives(
            values={key: value for key, value in objectives.values.items() if key != "level"},
            profile=profile,
        )
        distance = scalar(without_level)
        with_level = scalar(objectives)
        if distance is None or not math.isfinite(distance):
            raise ValueError(f"no finite {profile} audio distance is measurable")
        # Preserve objective order for stable floating-point summation across
        # different hash seeds and verdict-time rescoring.
        measured = {key: value for key, value in objectives.values.items()
                    if key != "level" and value is not None and weights.get(key, 0) > 0}
        denominator = sum(weights[key] for key in measured)
        scores[label] = {
            "distance": distance,
            "distance_with_level": with_level,
            "objectives": objectives.to_dict(),
            "effective_weights": {key: weights[key] / denominator for key in measured},
        }
    detail = {label: scores[label]["objectives"]["detail"] for label in ("A", "B")}
    coverage_dimensions = (set(detail["A"]) | set(detail["B"]))
    if profile == "unpaired-v3":
        coverage_dimensions = {dimension for dimension in coverage_dimensions
                               if dimension != "level" and weights.get(dimension, 0) > 0}
    term_coverage_equal = {
        dimension: set(detail["A"].get(dimension, {})) ==
                   set(detail["B"].get(dimension, {}))
        for dimension in coverage_dimensions
    }
    coverage_equal = scores["A"]["effective_weights"] == scores["B"]["effective_weights"]
    score_a, score_b = scores["A"]["distance"], scores["B"]["distance"]
    gap = score_b - score_a
    prediction = ("indistinguishable" if math.isclose(gap, 0.0, rel_tol=0,
                                                       abs_tol=1e-9)
                  else "A" if gap > 0 else "B")
    return {
        "schema": f"listening-match-{version}-prediction-1",
        "profile": profile,
        "profile_sha256": sha256(PROFILE_PATHS[int(version[1:]) - 1]),
        "scope": "audio-only; level excluded for the primary distance; no preset penalties",
        "alternatives": scores,
        "prediction": prediction,
        "distance_B_minus_A": gap,
        "prediction_comparable": coverage_equal and all(term_coverage_equal.values()),
        "coverage_equal": coverage_equal,
        "term_coverage_equal": term_coverage_equal,
    }


def _match_v2_prediction(target, alternatives: dict) -> dict:
    return _match_prediction(target, alternatives, "unpaired-v2")


def _match_v3_prediction(target, alternatives: dict) -> dict:
    return _match_prediction(target, alternatives, "unpaired-v3")


def score_record(record: dict, cache: dict | None = None, *, include_match_v2: bool = False,
                 include_match_v3: bool = False) -> dict:
    """Return a score sidecar; preserve the caller's verdict and source descriptors.

    Cache is process-local, content-addressed, and never substitutes for checking
    the files. Historical records without trustworthy sources remain unscored.
    """
    import json
    result = {key: value for key, value in record.items() if key not in
              ("objective_scoring", "agreement", "agreement_with_level",
               "agreement_match_v2", "agreement_match_v3", "objective_profiles_frozen",
               "scoring_error")}
    if set(record.get("alternatives", {})) != {"A", "B"}:
        raise ValueError("exactly two explicitly mapped alternatives A and B are required")
    if not record.get("target_id"):
        raise ValueError("an explicit target_id is required; repeats must share it")
    cache = {} if cache is None else cache
    profile = "unpaired-v1"
    profile_data = load_profile(profile)

    def printed(spec, regime):
        key = json.dumps({"source": spec, "regime": regime}, sort_keys=True)
        if key not in cache:
            cache[key] = fingerprint(_audio(spec), regime=regime, excerpt_s=None)
        elif sha256(Path(spec["path"]).expanduser()) != spec.get("sha256"):
            raise ValueError("cached audio hash changed")
        return cache[key]

    target = printed(record["reference"], record["reference"]["regime"])
    scores, alternative_fps = {}, {}
    for label, spec in record["alternatives"].items():
        fp = printed(spec, "probe")
        alternative_fps[label] = fp
        objectives = compare(target, fp, profile=profile)
        without_level = Objectives(values={key: value for key, value in objectives.values.items() if key != "level"}, profile=profile)
        distance = scalar(without_level)
        distance_with_level = scalar(objectives)
        if distance is None or not math.isfinite(distance):
            raise ValueError("no finite audio distance is measurable")
        measured = {key: value for key, value in objectives.values.items()
                    if key != "level" and value is not None and profile_data["weights"].get(key, 0) > 0}
        denominator = sum(profile_data["weights"][key] for key in measured)
        scores[label] = {"distance": distance, "distance_with_level": distance_with_level, "objectives": objectives.to_dict(),
                         "effective_weights": {key: profile_data["weights"][key] / denominator for key in measured},
                         "fingerprint": fp.to_dict()}
    score_a, score_b = (scores[label]["distance"] for label in ("A", "B"))
    prediction = "indistinguishable" if math.isclose(score_a, score_b, rel_tol=0, abs_tol=1e-9) else ("A" if score_a < score_b else "B")
    full_a, full_b = (scores[label]["distance_with_level"] for label in ("A", "B"))
    with_level_prediction = "indistinguishable" if math.isclose(full_a, full_b, rel_tol=0, abs_tol=1e-9) else ("A" if full_a < full_b else "B")
    term_coverage_equal = {
        dimension: set(scores["A"]["objectives"]["detail"].get(dimension, {})) ==
                   set(scores["B"]["objectives"]["detail"].get(dimension, {}))
        for dimension in (set(scores["A"]["objectives"]["detail"]) |
                          set(scores["B"]["objectives"]["detail"]))
    }
    coverage_equal = scores["A"]["effective_weights"] == scores["B"]["effective_weights"]
    comparable_coverage = coverage_equal and all(term_coverage_equal.values())
    result["objective_scoring"] = {
        "schema": "listening-objective-v1", "profile": profile,
        "scope": "audio-only; same profile and compare/scalar code as matching; not the full optimizer score",
        "primary_excluded_audio_terms": ["level"],
        "level_policy": "Primary distance excludes level and renormalizes remaining measured weights; standard audio score retained as distance_with_level. Listening deliberately removes loudness differences.",
        "unavailable_non_audio_terms": ["prior_deviation", "complexity"],
        "profile_sha256": sha256(PROFILE_PATH), "implementation_sha256": implementation_hashes(),
        "reference_fingerprint": target.to_dict(), "alternatives": scores,
        "prediction": prediction, "distance_B_minus_A": score_b - score_a,
        "prediction_with_level": with_level_prediction,
        "prediction_comparable": comparable_coverage,
        "level_changes_prediction": prediction != with_level_prediction,
        "tie_policy": "1e-9 numerical equality only; not a perceptual or backend-noise threshold",
        "coverage_equal": coverage_equal,
        "term_coverage_equal": term_coverage_equal,
    }
    result["objective_scoring"]["common_term_sensitivity"] = common_term_sensitivity(
        result["objective_scoring"])
    if include_match_v2 or include_match_v3:
        result["objective_profiles_frozen"] = ["unpaired-v1", "unpaired-v2"]
        result["objective_scoring"]["match_v2"] = _match_v2_prediction(
            target, alternative_fps)
    if include_match_v3:
        result["objective_profiles_frozen"].append("unpaired-v3")
        result["objective_scoring"]["match_v3"] = _match_v3_prediction(
            target, alternative_fps)
    from match.renderer_offline import new_instance_per_render
    provenance = record.get("render_provenance") or {}
    known_models = {"morgan": {"AC20", "PR12", "SW50R"},
                    "toneking": {"Rhythm Channel", "Lead Channel"},
                    "toneking_x": {"Rhythm", "Lead"}}
    result["objective_scoring"]["amp_model_unknown"] = [
        label for label in ("A", "B")
        if provenance.get(label, {}).get("amp_model") != "non-Morgan"
        and provenance.get(label, {}).get("amp_model") not in
        known_models.get(provenance.get(label, {}).get("pack", "morgan"), set())
    ]
    result["objective_scoring"]["ac20_history_uncertain"] = [
        label for label in ("A", "B")
        if provenance.get(label, {}).get("amp_model") == "AC20"
        and not verified_fresh_ac20(provenance[label], record["alternatives"][label])
        and not new_instance_per_render(provenance[label].get("renderer"))
    ]
    return attach_verdict(result, record.get("verdict") or {})


def attach_verdict(scored: dict, verdict: dict) -> dict:
    """Compare a listener's answers with *frozen* scores, without rescoring audio."""
    scoring = scored.get("objective_scoring")
    if not isinstance(scoring, dict) or scoring.get("schema") != "listening-objective-v1":
        raise ValueError("a frozen listening-objective-v1 score is required")
    result = {**scored, "verdict": dict(verdict), "agreement": {},
              "agreement_with_level": {}}
    comparable_coverage = scoring["prediction_comparable"]
    match_v2 = scoring.get("match_v2")
    if match_v2 is not None:
        result["agreement_match_v2"] = {}
    match_v3 = scoring.get("match_v3")
    if match_v3 is not None:
        result["agreement_match_v3"] = {}

    def decision(answer, prediction, comparable):
        if answer is None:
            return {"status": "no_verdict", "agrees": None}
        if not comparable:
            return {"status": "unequal_coverage", "agrees": None}
        if answer == "indistinguishable":
            return {"status": "listener_tie", "agrees": prediction == answer}
        if prediction == "indistinguishable":
            return {"status": "objective_tie", "agrees": False}
        agrees = answer == prediction
        return {"status": "agree" if agrees else "disagree", "agrees": agrees}

    for question in ("closer", "preferred"):
        answer = verdict.get(question)
        if answer not in (None, "A", "B", "indistinguishable"):
            raise ValueError(f"invalid {question} verdict: {answer!r}")
        for field, prediction in (("agreement", scoring["prediction"]),
                                  ("agreement_with_level", scoring["prediction_with_level"])):
            result[field][question] = decision(answer, prediction, comparable_coverage)
        if match_v2 is not None:
            result["agreement_match_v2"][question] = decision(
                answer, match_v2["prediction"], match_v2["prediction_comparable"])
        if match_v3 is not None:
            result["agreement_match_v3"][question] = decision(
                answer, match_v3["prediction"], match_v3["prediction_comparable"])
    return result


def verify_frozen_prediction(frozen: dict, recomputed: dict) -> None:
    """Reject a rescore that would silently replace a pre-listening prediction.

    The source hashes are checked by ``score_record`` first. This compares
    objective results, not non-scoring metadata such as an implementation hash,
    so old keys remain readable when code changes without changing a score.
    """
    if frozen.get("objective_profiles_frozen") != recomputed.get("objective_profiles_frozen"):
        raise ValueError("frozen listening prediction changed: objective_profiles_frozen")
    old = frozen.get("objective_scoring") or {}
    new = recomputed.get("objective_scoring") or {}
    for field in ("schema", "profile", "profile_sha256", "prediction",
                  "prediction_with_level", "prediction_comparable",
                  "coverage_equal", "term_coverage_equal", "distance_B_minus_A"):
        if old.get(field) != new.get(field):
            raise ValueError(f"frozen listening prediction changed: {field}")
    for label in ("A", "B"):
        before = (old.get("alternatives") or {}).get(label) or {}
        after = (new.get("alternatives") or {}).get(label) or {}
        for field in ("distance", "distance_with_level", "objectives", "effective_weights"):
            if before.get(field) != after.get(field):
                raise ValueError(f"frozen listening prediction changed: {label}.{field}")
    if old.get("match_v2") != new.get("match_v2"):
        raise ValueError("frozen listening prediction changed: match_v2")
    if old.get("match_v3") != new.get("match_v3"):
        raise ValueError("frozen listening prediction changed: match_v3")


def _valid_frozen_match(record: dict, profile: str) -> dict | None:
    """Return a structurally valid frozen prediction, otherwise no evidence.

    A caller-supplied JSON field alone cannot prove when it was written. The
    marker and structure checks prevent damaged or old records from silently
    contributing to a prospective aggregate; the source key remains private.
    """
    profiles = record.get("objective_profiles_frozen")
    old = ["unpaired-v1", "unpaired-v2"]
    current = [*old, "unpaired-v3"]
    if profiles not in ((old, current) if profile == "unpaired-v2" else (current,)):
        return None
    scoring = record.get("objective_scoring")
    if not isinstance(scoring, dict):
        return None
    if profiles == old and "match_v3" in scoring:
        return None
    version = profile.removeprefix("unpaired-")
    prediction = scoring.get(f"match_{version}")
    if not isinstance(prediction, dict) or (
        prediction.get("schema") != f"listening-match-{version}-prediction-1" or
        prediction.get("profile") != profile or
        prediction.get("profile_sha256") != sha256(PROFILE_PATHS[int(version[1:]) - 1])
    ):
        return None
    alternatives = prediction.get("alternatives")
    if not isinstance(alternatives, dict) or set(alternatives) != {"A", "B"}:
        return None
    profile_weights = load_profile(profile)["weights"]
    for label in ("A", "B"):
        alternative = alternatives[label]
        if not isinstance(alternative, dict):
            return None
        distance = alternative.get("distance")
        objectives = alternative.get("objectives")
        if (not isinstance(distance, (int, float)) or not math.isfinite(distance) or
                not isinstance(objectives, dict) or
                objectives.get("profile") != profile):
            return None
        detail = objectives.get("detail")
        values = objectives.get("values")
        if (not isinstance(detail, dict) or not isinstance(values, dict) or
                set(values) != set(detail) | {"prior_deviation", "complexity"} or
                values["prior_deviation"] is not None or values["complexity"] is not None):
            return None
        for dimension, terms in detail.items():
            if (not isinstance(terms, dict) or
                    any(not isinstance(value, (int, float)) or not math.isfinite(value)
                        for value in terms.values())):
                return None
            expected_value = sum(terms.values()) / len(terms) if terms else None
            observed_value = values[dimension]
            if expected_value is None:
                if observed_value is not None:
                    return None
            elif (not isinstance(observed_value, (int, float)) or
                  not math.isfinite(observed_value) or
                  not math.isclose(expected_value, observed_value, rel_tol=0, abs_tol=1e-9)):
                return None
        measured = {name: value for name, value in values.items()
                    if name != "level" and value is not None and profile_weights.get(name, 0) > 0}
        denominator = sum(profile_weights[name] for name in measured)
        if denominator <= 0:
            return None
        expected_weights = {name: profile_weights[name] / denominator for name in measured}
        if alternative.get("effective_weights") != expected_weights:
            return None
        expected_distance = sum(profile_weights[name] * value for name, value in measured.items()) / denominator
        if not math.isclose(distance, expected_distance, rel_tol=0, abs_tol=1e-9):
            return None
        with_level = scalar(Objectives(values=values, profile=profile))
        stored_with_level = alternative.get("distance_with_level")
        if (with_level is None or not isinstance(stored_with_level, (int, float)) or
                not math.isclose(with_level, stored_with_level, rel_tol=0, abs_tol=1e-9)):
            return None
    detail = {label: alternatives[label]["objectives"]["detail"] for label in ("A", "B")}
    dimensions = set(detail["A"]) | set(detail["B"])
    if any(not isinstance(detail[label].get(dimension, {}), dict)
           for label in ("A", "B") for dimension in dimensions):
        return None
    if profile == "unpaired-v3":
        dimensions = {dimension for dimension in dimensions
                      if dimension != "level" and profile_weights.get(dimension, 0) > 0}
    term_equal = {dimension: set(detail["A"].get(dimension, {})) ==
                  set(detail["B"].get(dimension, {})) for dimension in dimensions}
    coverage_equal = alternatives["A"]["effective_weights"] == alternatives["B"]["effective_weights"]
    comparable = coverage_equal and all(term_equal.values())
    gap = alternatives["B"]["distance"] - alternatives["A"]["distance"]
    predicted_label = ("indistinguishable" if math.isclose(gap, 0.0, rel_tol=0,
                                                            abs_tol=1e-9)
                       else "A" if gap > 0 else "B")
    stored_gap = prediction.get("distance_B_minus_A")
    if (not isinstance(stored_gap, (int, float)) or
            not math.isclose(gap, stored_gap, rel_tol=0, abs_tol=1e-9) or
            prediction.get("prediction") != predicted_label or
            prediction.get("term_coverage_equal") != term_equal or
            prediction.get("coverage_equal") is not coverage_equal or
            prediction.get("prediction_comparable") is not comparable):
        return None
    return prediction


def valid_frozen_match_v2(record: dict) -> dict | None:
    """Read only a v2 prediction that was marked as frozen before listening."""
    return _valid_frozen_match(record, "unpaired-v2")


def valid_frozen_match_v3(record: dict) -> dict | None:
    """Read only a v3 prediction that was marked as frozen before listening."""
    v2 = valid_frozen_match_v2(record)
    v3 = _valid_frozen_match(record, "unpaired-v3")
    if v2 is None or v3 is None:
        return None
    # Both profiles measure the same fingerprints with the same scales. A
    # backed verdict does not rescore audio, so a self-consistent but swapped
    # v3 A/B block must not be accepted as frozen evidence. The harmonic and
    # other zero-weight terms remain descriptive, not an agreement gate.
    if load_profile("unpaired-v2")["scales"] != load_profile("unpaired-v3")["scales"]:
        return None
    weighted = {name for name, weight in load_profile("unpaired-v3")["weights"].items()
                if weight > 0}
    for label in ("A", "B"):
        older = v2["alternatives"][label]["objectives"]
        newer = v3["alternatives"][label]["objectives"]
        if any(older[section].get(name) != newer[section].get(name)
               for section in ("values", "detail") for name in weighted):
            return None
    return v3


def agreement_report(records: list[dict]) -> dict:
    """One equal-weight descriptive summary per target, never an n of trials."""
    groups: dict[str, dict[str, Any]] = {}
    ids = [record["id"] for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate comparison ids")
    for record in records:
        target = record["target_id"]
        if target == "unassigned":
            continue
        group = groups.setdefault(target, {"comparisons": [], "closer": {}, "preferred": {}})
        group["comparisons"].append(record["id"])
        uncertain = bool(record.get("objective_scoring", {}).get("ac20_history_uncertain"))
        unknown = bool(record.get("objective_scoring", {}).get("amp_model_unknown"))
        group["ac20_history_uncertain_count_not_independent_n"] = (
            group.get("ac20_history_uncertain_count_not_independent_n", 0) + int(uncertain))
        group["amp_model_unknown_count_not_independent_n"] = (
            group.get("amp_model_unknown_count_not_independent_n", 0) + int(unknown))
        for question in ("closer", "preferred"):
            scoring = record.get("objective_scoring", {})
            unequal = (scoring.get("coverage_equal") is False or
                       scoring.get("prediction_comparable") is False or
                       any(value is False for value in scoring.get("term_coverage_equal", {}).values()))
            if "scoring_error" in record:
                status = "unscored"
            elif unequal:
                status = "unequal_coverage"
            else:
                status = record.get("agreement", {}).get(question, {}).get("status", "unscored")
            counts = group[question].setdefault("diagnostic_counts_not_independent_n", {})
            counts[status] = counts.get(status, 0) + 1
    for group in groups.values():
        for question in ("closer", "preferred"):
            row = group[question]
            counts = row["diagnostic_counts_not_independent_n"]
            decisive = counts.get("agree", 0) + counts.get("disagree", 0)
            row["decisive_agreement_fraction"] = None if not decisive else counts.get("agree", 0) / decisive
    summary = {}
    for question in ("closer", "preferred"):
        fractions = [group[question]["decisive_agreement_fraction"] for group in groups.values()
                     if group[question]["decisive_agreement_fraction"] is not None]
        summary[question] = {"target_groups_with_decisive_verdicts": len(fractions),
                             "equal_target_weighted_agreement": None if not fractions else sum(fractions) / len(fractions)}
    return {"schema": "listening-agreement-v1", "target_groups": groups, "summary": summary,
            "ungrouped_comparisons": [r["id"] for r in records if r["target_id"] == "unassigned"],
            "interpretation": "Descriptive audit only. Repeats and backed revisits share their target's single weight. Target independence must be justified externally; shared songs/listeners are not independent replicates. No significance claim, calibration or plateau is established.",
            "tie_policy": "Listener and objective ties reported separately, excluded from decisive fractions; unequal objective coverage is inconclusive; unknown preferences are not inferred."}


def _match_agreement_report(records: list[dict], profile: str) -> dict:
    """Report only named-profile predictions frozen in listening records.

    Earlier records remain unscored here. Never add a post-listening prediction
    to an old judgment and call it prospective.
    """
    version = profile.removeprefix("unpaired-")
    validator = (valid_frozen_match_v2 if profile == "unpaired-v2"
                 else valid_frozen_match_v3)
    mapped = []
    for record in records:
        scoring = record.get("objective_scoring")
        if not isinstance(scoring, dict):
            scoring = {}
        frozen = validator(record)
        verdict = record.get("verdict") or {}
        answers = {question: verdict.get(question) for question in ("closer", "preferred")}
        if any(answer not in (None, "A", "B", "indistinguishable")
               for answer in answers.values()):
            frozen = None
        agreement = {}
        if frozen is not None:
            for question, answer in answers.items():
                if answer is None:
                    status, agrees = "no_verdict", None
                elif not frozen["prediction_comparable"]:
                    status, agrees = "unequal_coverage", None
                elif answer == "indistinguishable":
                    status, agrees = "listener_tie", frozen["prediction"] == answer
                elif frozen["prediction"] == "indistinguishable":
                    status, agrees = "objective_tie", False
                else:
                    agrees = answer == frozen["prediction"]
                    status = "agree" if agrees else "disagree"
                agreement[question] = {"status": status, "agrees": agrees}
        mapped.append({
            **record,
            "objective_scoring": (
                {**frozen,
                 "ac20_history_uncertain": scoring.get("ac20_history_uncertain", []),
                 "amp_model_unknown": scoring.get("amp_model_unknown", [])}
                if frozen is not None else {}
            ),
            "agreement": agreement,
        })
    result = agreement_report(mapped)
    result["profile"] = profile
    if version == "v2":
        result["basis"] = ("Only v2 predictions present in the input records; caller must verify "
                           "they were frozen before listening; v1-only records are unscored")
    else:
        result["basis"] = ("Only v3 predictions present in the input records; caller must verify "
                           "they were frozen before listening; v1/v2-only records are unscored")
    return result


def match_v2_agreement_report(records: list[dict]) -> dict:
    return _match_agreement_report(records, "unpaired-v2")


def match_v3_agreement_report(records: list[dict]) -> dict:
    return _match_agreement_report(records, "unpaired-v3")

"""A failed call never silently removes later work or relaxes global guards."""


def split_attempt(ids, summary):
    clean = summary['clean_report_ids']
    assert clean == ids[:len(clean)] and len(clean) == len(set(clean))
    if summary['status'] == 'completed':
        assert clean == ids
        return clean, None, []
    if summary.get('failure_kind') not in ['oom', 'request_error']:
        raise RuntimeError('Non-skippable guard: ' + str(summary.get('failure_kind')))
    failed = summary.get('failed_report_id')
    assert len(clean) < len(ids) and failed == ids[len(clean)]
    return clean, failed, ids[len(clean) + 1:]

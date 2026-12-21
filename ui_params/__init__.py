# -*- coding: utf-8 -*-
"""ui_params：参数 / 工况界面与输入校验（马法镇负责）。

对外只产出一份符合 docs/data_contract.md v1.0 的 req.json。
"""
from .validator import Issue, ValidationError, build_request, validate, validate_form

__all__ = ["Issue", "ValidationError", "build_request", "validate", "validate_form"]

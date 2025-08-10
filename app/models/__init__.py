#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据模型模块

包含了应用的所有数据模型定义。
"""

from .candidate import Candidate
from .interview import Interview

__all__ = ['Candidate', 'Interview']
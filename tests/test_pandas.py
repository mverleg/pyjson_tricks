#!/usr/bin/env python
# -*- coding: utf-8 -*-

from collections import OrderedDict
import pytest
from numpy import float32, int64, longdouble, linspace, isnan
from numpy.testing import assert_equal
from pandas import Categorical, DataFrame, Series, array, date_range, period_range, to_datetime, to_timedelta
from pandas.testing import assert_frame_equal, assert_series_equal
from json_tricks import dumps, loads
from tests.test_bare import nonpdata


COLUMNS = OrderedDict((
	('name', ('Alfa', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot', 'Golf',
		'Hotel', 'India', 'Juliett',)),
	('count', linspace(0, 10, 10, dtype=int)),
	('real', linspace(0, 7.5, 10, dtype=float)),
	('special', (float('NaN'), float('+inf'), float('-inf'), float('+0'),
		float('-0'), 1, 2, 3, 4, 5)),
	#todo: other types?
))


def test_pandas_dataframe():
	df = DataFrame(COLUMNS, columns=tuple(COLUMNS.keys()))
	txt = dumps(df, allow_nan=True)
	back = loads(txt)
	assert isnan(back.iloc[0, -1])
	assert (df.equals(back))
	assert (df.dtypes == back.dtypes).all()
	df = DataFrame(COLUMNS, columns=tuple(COLUMNS.keys()))
	txt = dumps(df, primitives=True, allow_nan=True)
	back = loads(txt)
	assert isinstance(back, dict)
	assert isnan(back['special'][0])
	assert all(df.index.values == tuple(back.pop('index')))
	for name, col in back.items():
		assert name in COLUMNS
		assert_equal(list(COLUMNS[name]), col)


def test_pandas_series():
	for name, col in COLUMNS.items():
		ds = Series(data=col, name=name)
		txt = dumps(ds, allow_nan=True)
		back = loads(txt)
		assert (ds.equals(back))
		assert ds.dtype == back.dtype
	for name, col in COLUMNS.items():
		ds = Series(data=col, name=name)
		txt = dumps(ds, primitives=True, allow_nan=True)
		back = loads(txt)
		assert isinstance(back, dict)
		assert_equal(ds.index.values, back['index'])
		assert_equal(ds.to_numpy(), back['data'])


def test_pandas_mixed_with_other_types():
	df = DataFrame(COLUMNS, columns=tuple(COLUMNS.keys()))
	mixed = dict(
		complex=1+42j,
		frames=[df, df],
		**nonpdata
	)
	txt = dumps(mixed, allow_nan=True)
	back = loads(txt)
	assert mixed['frames'][0].equals(back['frames'][0]) and mixed['frames'][1].equals(back['frames'][1])
	del mixed['frames'], back['frames']  # cannot compare dataframes with '=='
	assert mixed == back




def test_pandas_dataframe_with_column_named_index():
	df = DataFrame({'index': [10, 20], 'other': [1, 2]}, index=[5, 6])
	back = loads(dumps(df))
	assert df.equals(back)
	assert list(back.index) == [5, 6]
	assert list(back['index']) == [10, 20]


def test_pandas_dataframe_with_default_columns():
	df = DataFrame([[1, 2], [3, 4]])
	assert df.equals(loads(dumps(df)))


def test_pandas_dataframe_with_integer_and_string_columns():
	df = DataFrame({7: [1, 2], 'index': [3, 4], -2: [0.5, 1.5]}, index=[5, 6])
	back = loads(dumps(df, sort_keys=True))
	assert df.equals(back)
	assert list(back.columns) == [7, 'index', -2]


@pytest.mark.parametrize('label', (int64(7), 1.5, float32(1.2), None))
def test_pandas_dataframe_with_scalar_column(label):
	df = DataFrame({label: [1], 'other': [2], 42: [3]})
	assert df.equals(loads(dumps(df, sort_keys=True)))


def test_pandas_dataframe_with_sorted_primitive_keys():
	df = DataFrame([[1, 2], [3, 4]])
	assert loads(dumps(df, primitives=True, sort_keys=True)) == {'0': [1, 3], '1': [2, 4], 'index': [0, 1]}
	df = DataFrame({True: [1], None: [2], 'other': [3]})
	assert loads(dumps(df, primitives=True, sort_keys=True)) == {'true': [1], 'null': [2], 'other': [3], 'index': [0]}


@pytest.mark.parametrize('label', (1, 1.5))
def test_pandas_dataframe_with_ambiguous_column_keys(label):
	df = DataFrame({label: [1], str(label): [2]})
	with pytest.raises(ValueError, match='column'):
		dumps(df)


def test_primitive_dataframe_keeps_reset_index_column():
	df = DataFrame({'x': [1, 2]}, index=[10, 20]).reset_index()
	assert loads(dumps(df, primitives=True)) == {'index': [10, 20], 'x': [1, 2]}


@pytest.mark.parametrize('columns', (
	(1, '1'), (True, 'true'), (None, 'null'), ('x', 'x'), ('index', 'index'),
))
def test_primitive_dataframe_rejects_duplicate_keys(columns):
	df = DataFrame([[1, 2, 3]], columns=columns + (7,))
	with pytest.raises(ValueError, match='Duplicate DataFrame column key'):
		dumps(df, primitives=True)


@pytest.mark.parametrize('column', (
	Series(['a', 'b', 'a'], dtype='category'),
	Series(array([1, None, 3], dtype='Int64')),
	Series(array([True, None, False], dtype='boolean')),
	Series(array(['a', None, 'c'], dtype='string')),
	Series(['a', None, 'c']),
	Series(date_range('2026-01-01 09:00', periods=3, tz='Asia/Tokyo').as_unit('us')),
	Series(date_range('2026-01-01 09:00', periods=3, tz='Asia/Tokyo').as_unit('ns')),
	Series(date_range('2026-01-01 09:00', periods=3)),
), ids=lambda column: str(column.dtype))
def test_pandas_types(column):
	column.name = 'col'
	assert_series_equal(loads(dumps(column, allow_nan=True)), column)
	df = DataFrame({'col': column.array, 'nr': [1, 2, 3]}, index=[5, 5, 7])
	assert_frame_equal(loads(dumps(df, allow_nan=True)), df)


@pytest.mark.parametrize('name', (None, 5, int64(7), 1.5, 'x'))
def test_pandas_series_name(name):
	back = loads(dumps(Series([1, 2], name=name)))
	assert back.name == name
	assert type(back.name) == type(getattr(name, 'item', lambda: name)())


@pytest.mark.parametrize('values', (['a', 'b'], ['a', None], ['a', 1]))
def test_pandas_object_series(values):
	series = Series(values, dtype=object)
	back = loads(dumps(series))
	assert_series_equal(back, series)
	assert list(back) == values


@pytest.mark.parametrize('values', (
	Categorical(['small', 'large', None], categories=['small', 'medium', 'large'], ordered=True),
	Categorical(['b', 'a', 'b'], categories=['b', 'a', 'z']),
	Categorical([3, 1, 3], categories=[3, 2, 1], ordered=True),
	Categorical([None, None, None], categories=['a']),
	Categorical(date_range('2026-01-01', periods=3), ordered=True),
), ids=('ordered', 'unordered', 'numbers', 'empty', 'dates'))
def test_pandas_categories(values):
	series = Series(values, name='col')
	assert_series_equal(loads(dumps(series, allow_nan=True)), series)
	df = DataFrame({'col': values, 'nr': [1, 2, 3], 'other': Categorical(['y', 'x', 'y'])})
	back = loads(dumps(df, allow_nan=True))
	assert_frame_equal(back, df)
	assert_frame_equal(back.sort_values('col'), df.sort_values('col'))


def test_pandas_categories_with_timezone():
	pytest.importorskip('pytz')
	series = Series(Categorical(date_range('2026-01-01', periods=3, tz='Asia/Tokyo'), ordered=True))
	assert_series_equal(loads(dumps(series)), series)


def test_pandas_categories_with_unparsable_type_raise():
	pytz = pytest.importorskip('pytz')
	series = Series(date_range('2026-01-01', periods=2, tz=pytz.FixedOffset(180))).astype('category')
	with pytest.raises(TypeError, match='FixedOffset'):
		dumps(series)
	with pytest.raises(TypeError, match='FixedOffset'):
		dumps(DataFrame({'col': series}))


@pytest.mark.parametrize('values', (
	to_datetime([1, 2000], unit='ns'),
	to_timedelta([1, 2000], unit='ns'),
), ids=('datetime', 'timedelta'))
def test_pandas_categories_with_nanoseconds_raise(values):
	with pytest.raises(ValueError, match='nanoseconds'):
		dumps(Series(Categorical(values)))


@pytest.mark.parametrize('values', (
	to_datetime(['2026-01-01', None, '2026-01-03']),
	to_timedelta(['1 day', None, '3 days']),
), ids=('datetime', 'timedelta'))
def test_pandas_categories_with_missing_time(values):
	series = Series(Categorical(values, ordered=True), name='col')
	assert_series_equal(loads(dumps(series)), series)
	df = DataFrame({'col': series})
	assert_frame_equal(loads(dumps(df)), df)


def test_pandas_stored_without_categories():
	series = loads('{"__pandas_series__": {"name": "x", "type": "category"}, "index": [0, 1], "data": ["b", "a"]}')
	assert_series_equal(series, Series(['b', 'a'], name='x', dtype='category'))


@pytest.mark.parametrize('name', (float('nan'), float('inf'), -float('inf')))
def test_pandas_not_finite_series_name(name):
	assert loads(dumps(Series([1, 2], name=name))).name == str(name)


def test_pandas_large_series_names():
	assert loads(dumps(Series([1, 2], name=10**400))).name == 10**400
	assert loads(dumps(Series([1, 2], name=longdouble(1.5)))).name == str(longdouble(1.5))


@pytest.mark.parametrize('dtype', ('period[M]', 'category'))
def test_pandas_period_raises(dtype):
	series = Series(period_range('2026-01', periods=2, freq='M')).astype(dtype)
	with pytest.raises(TypeError, match='period'):
		dumps(series)
	with pytest.raises(TypeError, match='period'):
		dumps(DataFrame({'col': series}))


@pytest.mark.parametrize('txt', (
	'{"__pandas_series__": {"name": "x", "type": "period[M]"}, "index": [0], "data": [null]}',
	'{"__pandas_dataframe__": {"column_order": ["x"], "types": ["period[M]"]}, "index": [0], "x": [null]}',
))
def test_pandas_stored_period_raises(txt):
	with pytest.raises(TypeError, match='period'):
		loads(txt)


@pytest.mark.parametrize('rows', (2, 3))
@pytest.mark.parametrize('column', ('value', 'index'))
def test_pandas_multiindex(rows, column):
	from pandas import MultiIndex
	index = MultiIndex.from_tuples([('FI', 'Helsinki'), ('FI', 'Turku'), ('SE', 'Stockholm')][:rows], names=['country', 'city'])
	series = Series(range(rows), index=index, name=column)
	assert_series_equal(loads(dumps(series)), series)
	df = series.to_frame()
	assert_frame_equal(loads(dumps(df)), df)


def test_pandas_grouped_dataframe():
	df = DataFrame({'country': ['FI', 'FI', 'SE'], 'year': [2024, 2025, 2024], 'sales': [10, 20, 30]})
	grouped = df.groupby(['country', 'year']).sum()
	back = loads(dumps(grouped))
	assert_frame_equal(back, grouped)
	assert back.loc[('FI', 2025), 'sales'] == 20

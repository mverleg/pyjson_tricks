
from re import DOTALL, compile as re_compile, escape


def strip_comment_line_with_symbol(line, start):
	return strip_comments(line, comment_symbols=(start,))


def strip_comments(string, comment_symbols=frozenset(('#', '//'))):
	"""
	Strip line comments from json. Comment symbols inside strings are kept.

	:param string: A string containing json with comments started by comment_symbols.
	:param comment_symbols: Iterable of symbols that start a line comment (default # or //).
	:return: The string with the comments removed.
	"""
	# Unlike splitlines(), only split on JSON line endings: e.g. U+2028 can occur inside strings.
	string = string.replace('\r\n', '\n').replace('\r', '\n').removesuffix('\n')
	if comment_symbols:
		# Match whole strings too, so that a comment is only looked for outside of them.
		pattern = r'("[^"\\]*(?:\\.[^"\\]*)*"?)|(?:' + '|'.join(escape(symbol) for symbol in comment_symbols) + r')[^\n]*'
		string = re_compile(pattern, DOTALL).sub(lambda match: match.group(1) or '', string)
	return '\n'.join(line.rstrip() for line in string.split('\n'))

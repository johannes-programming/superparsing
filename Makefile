.ONESHELL:
.NOTPARALLEL:
.PHONY: all add amend beautiful beautiful-other beautiful-py beautiful-toml black build canonicalize clean commit commit-version dist echo isort jacobus jacobus-other jacobus-py jacobus-toml logs make-superparsing py311 py312 py313 py314 py315 pypi pyproject-fmt rebase reset ruff ruff-unsafe test test-version toml-sorted upload version
SHELL := /bin/zsh
.SHELLFLAGS := -ec

all: beautiful
	$(MAKE) commit-version;

add:
	git add -A;

amend: add
	git commit --amend --no-edit;

beautiful: beautiful-other beautiful-py beautiful-toml

beautiful-other: jacobus-other
	rm -f setup.cfg
	touch setup.cfg

beautiful-py: jacobus-py ruff

beautiful-toml: canonicalize toml-sorted pyproject-fmt

black: make-superparsing
	conda run -n make-superparsing pip install 'black<26,>=24.5' >/dev/null;
	conda run -n make-superparsing black --line-length=79 . ;

build: beautiful make-superparsing
	conda run -n make-superparsing pip install 'build<2,>=1.3' >/dev/null;
	conda run -n make-superparsing python -m build >/dev/null;

canonicalize: make-superparsing
	conda run -n make-superparsing pip install -e make/canonicalize >/dev/null;
	conda run -n make-superparsing python -m canonicalize -- .;

clean:
	rm -fr 'dist/';
	rm -fr 'logs/';

commit: add
	git commit --allow-empty $(PARAMS);

commit-version: add make-superparsing
	conda run -n make-superparsing pip install 'toml-get<2,>=1.1' >/dev/null;
	git commit --allow-empty "$$(conda run -n make-superparsing python -m toml_get @make/toml-get.txt)";

dist: clean build

echo:
	echo $(PARAMS);

isort: make-superparsing
	conda run -n make-superparsing pip install 'isort<7,>=6.0' >/dev/null;
	conda run -n make-superparsing isort . ;

jacobus: jacobus-other jacobus-py jacobus-toml

jacobus-other: make-superparsing
	conda run -n make-superparsing pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-superparsing python -m jacobus @make/jacobus-empty.txt;
	cat make/manifest.txt >> MANIFEST.in;
	conda run -n make-superparsing python -m jacobus @make/jacobus-sort.txt;
	conda run -n make-superparsing python -m jacobus @make/jacobus-other-indent.txt;

jacobus-py: make-superparsing
	conda run -n make-superparsing pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-superparsing python -m jacobus @make/jacobus-py.txt;

jacobus-toml: make-superparsing
	conda run -n make-superparsing pip install 'jacobus<3,>=2.5' >/dev/null;
	conda run -n make-superparsing python -m jacobus @make/jacobus-toml.txt;

logs:
	mkdir -p logs/;

make-superparsing:
	conda run -n base python make/env.py --python=3.11 -- make-superparsing;

py311:
	conda run -n base python make/env.py --python=3.11 -- py311;

py312:
	conda run -n base python make/env.py --python=3.12 -- py312;

py313:
	conda run -n base python make/env.py --python=3.13 -- py313;

py314:
	conda run -n base python make/env.py --python=3.14 -- py314;

py315:
	conda run -n base python make/env.py --python=3.15 -- py315;

pypi: dist
	$(MAKE) upload;

pyproject-fmt: make-superparsing
	conda run -n make-superparsing pip install "pyproject-fmt<3,>=2.30";
	conda run -n make-superparsing pyproject-fmt pyproject.toml >/dev/null 2>/dev/null || conda run -n make-superparsing pyproject-fmt --check pyproject.toml;
	conda run -n make-superparsing pyproject-fmt make/canonicalize/pyproject.toml >/dev/null 2>/dev/null || conda run -n make-superparsing pyproject-fmt --check make/canonicalize/pyproject.toml;

rebase:
	git rebase --empty=drop --interactive $(PARAMS);

reset:
	git reset HEAD~1;

ruff: make-superparsing logs
	conda run -n make-superparsing python -m pip install "ruff<1,>=0.14";
	conda run -n make-superparsing ruff check --fix . >logs/ruff-fix-out.txt 2>logs/ruff-fix-err.txt;
	conda run -n make-superparsing ruff format . >logs/ruff-format-out.txt 2>logs/ruff-format-err.txt;

ruff-unsafe: make-superparsing
	conda run -n make-superparsing ruff check --fix --unsafe-fixes .;

test: IGNORE_FAILURE := || true
test-version: IGNORE_FAILURE :=

test test-version: dist make-superparsing logs
	conda run -n make-superparsing pip install "style-checker<0.3,>=0.2.40";
	conda run -n make-superparsing python -m style_checker -- "**/*.py" > logs/style-out.txt 2> logs/style-err.txt $(IGNORE_FAILURE);
	conda run -n base python make/env.py --python=3.11 --recreate -- mypy-superparsing >/dev/null;
	conda run -n mypy-superparsing pip install dist/*.tar.gz >/dev/null;
	conda run -n mypy-superparsing python run_introspection.py > logs/introspection-out.txt 2> logs/introspection-err.txt $(IGNORE_FAILURE);
	conda run -n mypy-superparsing pip install "mypy<3,>=2.4" >/dev/null;
	conda run -n mypy-superparsing python -m mypy --strict -p superparsing > logs/mypy-pkg-out.txt 2> logs/mypy-pkg-err.txt $(IGNORE_FAILURE);
	conda run -n mypy-superparsing python -m mypy --exclude build --exclude dist --exclude make --strict . > logs/mypy-dir-out.txt 2> logs/mypy-dir-err.txt $(IGNORE_FAILURE);
	conda run -n make-superparsing pip install "mypy<3,>=2.4" >/dev/null;
	conda run -n make-superparsing python -m mypy --strict -- make > logs/mypy-make-out.txt 2> logs/mypy-make-err.txt $(IGNORE_FAILURE);
	conda run -n base python make/env.py --python=3.11 --recreate tests-superparsing >/dev/null;
	conda run -n tests-superparsing pip install dist/*.tar.gz >/dev/null;
	conda run -n tests-superparsing python run_tests.py > logs/tests-out.txt 2> logs/tests-err.txt $(IGNORE_FAILURE);

toml-sorted: make-superparsing
	conda run -n make-superparsing pip install 'toml-sorted<3,>=2.2' >/dev/null;
	conda run -n make-superparsing python -m toml_sorted @make/toml-sorted-all.txt;
	conda run -n make-superparsing python -m toml_sorted @make/toml-sorted-pyproject.txt;

upload: make-superparsing
	conda run -n make-superparsing pip install 'twine<7,>=5.2' >/dev/null;
	conda run -n make-superparsing twine upload 'dist/*';

version:
	$(MAKE) test-version;
	$(MAKE) commit-version;
	$(MAKE) upload;

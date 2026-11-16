all: test run
run: main.py validator.py
	python3 main.py
test: main.py validator.py test_validator.py
	python3 -m unittest -v test_validator.py  
clean: 
	rm -r __pycache__	

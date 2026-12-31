#!/bin/bash
# Compile et exécute un petit programme dans chaque langage, avec l'utilisateur et le shell des boîtes.
# Lancé pendant la construction de l'image : si un langage ne marche pas, la construction échoue.
set -euo pipefail
d=$(mktemp -d) && cd "$d"
export HOME="$d"
essai() { echo "== $1"; bash -lc "cd '$d' && $2"; }

printf '#include <stdio.h>\nint main(void){puts("ok");return 0;}\n' > a.c
printf '#include <iostream>\nint main(){std::cout<<"ok\\n";}\n' > a.cpp
printf 'public class A{public static void main(String[] a){System.out.println("ok");}}\n' > A.java
printf 'fun main() = println("ok")\n' > k.kt
printf '@main def bonjour() = println("ok")\n' > s.scala
printf 'package main\nimport "fmt"\nfunc main(){fmt.Println("ok")}\n' > g.go
printf 'fn main(){println!("ok");}\n' > r.rs
printf 'print("ok")\n' > w.swift
printf 'void main(){print("ok");}\n' > d.dart
printf 'const x: string = "ok"; console.log(x);\n' > t.ts
printf "program p\nprint *, 'ok'\nend program\n" > f.f90
printf "program p; begin writeln('ok') end.\n" > p.pas
printf 'main = putStrLn "ok"\n' > h.hs
printf 'print_endline "ok"\n' > o.ml
printf 'global _start\nsection .text\n_start:\nmov rax,60\nxor rdi,rdi\nsyscall\n' > n.asm

essai "C" "gcc a.c -o ac && ./ac"
essai "C++" "g++ a.cpp -o acpp && ./acpp"
essai "CMake" "cmake --version"
essai "Java" "javac A.java && java A"
essai "Kotlin" "kotlinc k.kt -include-runtime -d k.jar && java -jar k.jar"
essai "Scala" "mkdir -p so && scalac -d so s.scala && java -cp so:\$(find /opt/scala/maven2 -name 'scala-library*.jar' -o -name 'scala3-library*.jar' | tr '\n' ':') bonjour"
essai "Go" "go run g.go"
essai "Rust" "rustc r.rs -o rr && ./rr && cargo --version"
essai "C#" "mkdir -p vide && dotnet new console -o cs --no-restore && dotnet restore cs --source '$d/vide' && dotnet run --project cs --no-restore"
essai "Swift" "swiftc w.swift -o ws && ./ws"
essai "Dart" "dart run d.dart"
essai "TypeScript" "tsc t.ts && node t.js"
essai "PHP" "php -r 'echo 1;'"
essai "Ruby" "ruby -e 'puts 1'"
essai "Perl" "perl -e 'print 1'"
essai "Lua" "lua5.4 -e 'print(1)'"
essai "R" "Rscript -e 'cat(1)'"
essai "Julia" "julia -e 'println(1)'"
essai "Fortran" "gfortran f.f90 -o ff && ./ff"
essai "Pascal" "fpc -v0 p.pas && ./p"
essai "Haskell" "ghc h.hs -o hh && ./hh"
essai "OCaml" "ocamlopt o.ml -o om && ./om"
essai "Assembleur" "nasm -f elf64 n.asm -o n.o && ld n.o -o nn && ./nn"
essai "Lisp" "sbcl --noinform --non-interactive --eval '(print 1)'"
essai "Prolog" "swipl -g 'write(1),halt.'"
essai "Erlang" "erl -noshell -eval 'io:format(\"ok\"), halt().'"
essai "Elixir" "elixir -e 'IO.puts(1)'"
essai "SQLite" "sqlite3 :memory: 'select 1'"
essai "Documents (bibliothèques)" "python -c 'import docx, pptx, openpyxl, lxml, pypdf, pdfplumber, pypdfium2, reportlab, ocrmypdf'"
essai "Documents (programmes)" "qpdf --version && pdftotext -v && pdftoppm -v && pandoc --version && gs --version && ocrmypdf --version"
essai "LibreOffice (Word vers PDF)" "echo bonjour > o.txt && HOME='$d' soffice --headless --convert-to docx o.txt && HOME='$d' soffice --headless --convert-to pdf o.docx && test -s o.pdf"

cd / && rm -rf "$d"

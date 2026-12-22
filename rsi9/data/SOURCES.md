# The streams: fifty kinds of real data

`streams.npz` holds, for every kind, four excerpts of 16,384 bytes. `build.py` downloads the sources and
cuts them (`python -m rsi9.data.build --raw DIR --out rsi9/data/streams.npz`); a few addresses follow a
publisher's latest version, so a later build can differ and the committed file is what the experiments read.

The kinds were put into three pools before any learner read them:

* **train** (16): a life is awake in these, and its sleeps search on them (instances 0 to 2);
* **gate** (12): never awake in, never searched on; a line is taken into the learner itself only if it
  helps here too (instances 0 to 2). Instance 3 of both pools was used in development;
* **sealed** (22): read by the registered test only.

| Pool | Kind | What it is | Source and terms |
| --- | --- | --- | --- |
| train | prose_english | four English novels | Project Gutenberg 1342, 2701, 1661, 84; public domain in the USA |
| train | code_c | C source | Lua (MIT), zlib (zlib licence), SQLite (public domain), CPython (PSF) |
| train | code_python | Python source | CPython 3.12.0 standard library (PSF) |
| train | machine_code_x86 | the `.text` of x86-64 libraries | wheels of NumPy, lxml, Pillow, SciPy (BSD, HPND) |
| train | photo_gray | raw 8-bit photographs, four widths | SciPy's face and ascent (public domain), scikit-image's camera (CC0), scikit-learn's china.jpg (CC BY 2.0) |
| train | speech_pcm16 | a spoken sentence, 16-bit samples | VOiCES, as in the PyTorch audio tutorials (CC BY 4.0) |
| train | table_weather | daily weather as CSV | NOAA, through vega-datasets (public domain) |
| train | json_earthquakes | a GeoJSON feed | USGS, through vega-datasets (public domain) |
| train | dna_bacterium | the genome of *E. coli* K-12 as letters | NCBI GCF_000005845.2 (public domain) |
| train | ecg_mit_bih | two-lead electrocardiograms, format 212 | PhysioNet, MIT-BIH Arrhythmia Database (ODC-BY 1.0) |
| train | digits_labelled | 8 x 8 handwritten digits, each followed by its label | UCI, through scikit-learn (CC BY 4.0) |
| train | html_book | HTML | Project Gutenberg (public domain in the USA) |
| train | dynamics_cartpole | records of a balanced pole, simulated | `build.py` |
| train | planets_float32 | a table of planets as 32-bit floats | NASA Exoplanet Archive |
| train | java_class | Java class files | Apache Commons Lang 3.14.0 (Apache-2.0) |
| train | smiles_molecules | molecules as SMILES strings | the ESOL data (Delaney 2004), through DeepChem (MIT) |
| gate | prose_french | a French novel | Project Gutenberg 13951 (public domain in the USA) |
| gate | code_javascript | JavaScript | jQuery 3.7.1 (MIT) |
| gate | photo_rgb | raw colour photographs, four widths | scikit-image: astronaut (NASA), coffee, chelsea, rocket (CC0, public domain) |
| gate | table_co2 | daily CO2 at Mauna Loa as CSV | NOAA GML (public domain) |
| gate | chess_games | games in PGN | lichess.org open database, 2013-01 (CC0) |
| gate | icons_svg | SVG icons | Bootstrap Icons 1.11.3 (MIT) |
| gate | dynamics_pendulum | records of a driven pendulum, simulated | `build.py` |
| gate | clothing_labelled | small pictures of clothing, each followed by its label | Fashion-MNIST (MIT) |
| gate | proteins_fasta | protein sequences | UniProt (CC BY 4.0) |
| gate | walking_accelerometer | six channels worn while walking | PhysioNet, Long Term Movement Monitoring (ODC-BY 1.0) |
| gate | bytecode_python | Python byte code | compiled from CPython 3.12.0's library (PSF) by Python 3.13 |
| gate | markdown_docs | documentation in Markdown | CommonMark spec (CC BY-SA 4.0), Node.js (MIT), the Rust book (MIT, Apache-2.0) |
| sealed | scripts_non_latin | the Universal Declaration of Human Rights in Greek, Russian, Hindi and Japanese (UTF-8) | UDHR in Unicode, through NLTK |
| sealed | verse_finnish | the Kalevala | Project Gutenberg 7000 (public domain in the USA) |
| sealed | webassembly | a WebAssembly module | SQLite 3.46.1 (public domain) |
| sealed | machine_code_arm64 | the `.text` of AArch64 libraries | wheels of NumPy, lxml, Pillow, SciPy (BSD, HPND) |
| sealed | protein_structures | atom records of four structures | RCSB PDB 4HHB, 1BNA, 1TIM, 6LU7 (CC0) |
| sealed | elevation_int16 | terrain heights, 16-bit | USGS, and a topography grid, through Matplotlib's sample data |
| sealed | brain_scan_int16 | a slice of a magnetic resonance scan, 16-bit | Matplotlib's sample data |
| sealed | train_whistle_pcm16 | a steam whistle, 16-bit samples | recording by D. Simion, as in the PyTorch audio tutorials |
| sealed | font_outlines | glyph tables of TrueType fonts | DejaVu and STIX fonts, through Matplotlib (free font licences) |
| sealed | exoplanet_xml | planetary systems in XML | Open Exoplanet Catalogue (MIT) |
| sealed | prices_csv | monthly prices as CSV | datasets/s-and-p-500 and datasets/gold-prices (PDDL) |
| sealed | code_lisp | Scheme source | reference implementations of SRFI 1, 13 and 43 (their free licences) |
| sealed | code_fortran | Fortran 77 source | LAPACK 3.12.0 (BSD) |
| sealed | sql_dump | SQL statements | Chinook database 1.4.5 (MIT) |
| sealed | mesh_obj | a triangle mesh | the Utah teapot (public domain) |
| sealed | music_midi | MIDI files | J. S. Bach, typeset by the Mutopia Project (public domain or CC BY-SA, by piece) |
| sealed | eeg_int16 | sixty-four channels of an electroencephalogram | PhysioNet, EEG Motor Movement/Imagery (ODC-BY 1.0) |
| sealed | dynamics_lorenz96 | eight coupled chaotic variables, simulated | `build.py` |
| sealed | agent_log_maze | what an agent in a maze sees, does and earns, simulated | `build.py` |
| sealed | genome_annotation | a GFF3 table | NCBI GCF_000005845.2 (public domain) |
| sealed | coastlines_geojson | coastlines | Natural Earth 5.1.2 (public domain) |
| sealed | forms_labelled | tumour and wine measurements with the diagnosis or class at the end of each line | UCI, through scikit-learn (CC BY 4.0) |

Kinds of one pool resemble kinds of another to different degrees (machine code of two processors,
prose in three languages). That is intended: the readings report every kind by itself.

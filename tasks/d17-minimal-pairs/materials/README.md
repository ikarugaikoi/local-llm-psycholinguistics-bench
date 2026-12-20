# 校样夹 / contrast cards

One row is one contrast. The importer writes the left and right sentence columns into
`good_*` and `bad_*` for historical reasons. In the pilot all four printers had
the acceptable version on the left. The printer setting is constant within a sheet
within a round, but is set again when the cards are reprinted. The signed-off
examples in `proofs/<round>.tsv` identify the acceptable sentence by SID. Use them
to recover orientation, even when model preferences are weak. SIDs have no polarity.

case_frame tests the object marker, finite_quote the ending of an embedded quotation,
shika the negative licensor of しか, and te_aspect the form before いる.
Receipts have one row per sentence, in completion order. The field logp_sentence
is the sum including the stop token. Token counts are kept for the inference log.

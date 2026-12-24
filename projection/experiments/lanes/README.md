# Source of the alternatives

The Dec 23 research archive ([archived input]) supplied the four independent patches, FINDINGS, BUILD, VERIFY, SOURCES, REPLAY and evidence directory. All paths in those research documents refer to that original archive. The replay scripts are included here. These are prior trials, separate from logs/build_20261223. Apply one patch at a time to a disposable S05 core with patch -p1 after reversing the complete build patch. No alternative is part of a synthesis source list.

The new compare_20261223.sh and proof_20261223.py run from the candidate package root. They recover the S05 lane by reverse patch and verify its digest. The SAT miter extracts the actual before/after assignment and compares it for arbitrary o, cs, aid and neg. A negative control removes the carry nibble. The xcup comparison stops before LUT mapping. Full Vivado reports are still required.

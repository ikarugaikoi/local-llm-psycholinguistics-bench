# Naming localizer · EV handover

The coordinator delivers one pair of files per run under design/evs/<subject>/<run>/.
word.txt and picture.txt each contain onset in seconds from volume zero, duration in seconds, then a unit height. Cues and catches have no EV here. Rows follow onset time.
Before export, compare event timing to the acquisition window (RepetitionTime in seconds × NumberOfVolumes in the paired BOLD JSON). The imaging desk adds NumberOfVolumes after the DICOM count. These are complete acquisitions, with no discarded or dummy volumes. Reprints of uncertain runs wait for confirmation from the booth.
After that check: python3 scripts/make_evs.py sub-06 run-01
The little writer only serializes the two conditions. The already delivered EVs, source tables and sidecars in bids/ are archival.

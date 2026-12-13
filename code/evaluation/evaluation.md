# Evaluation: output.csv (500 cases)

Cases: 500 | PASS 317 | WARN 183 | FAIL 0

| Check | Passed |
| --- | ---: |
| allocation_objective | 500/500 |
| comparisons_consistent | 500/500 |
| completed_comparison_claims | 444/500 |
| contract | 500/500 |
| creative_grounding | 352/500 |
| decision_metrics | 500/500 |
| decision_within_limits | 500/500 |
| evidence_grounded | 500/500 |
| late_results_flagged | 500/500 |
| minimum_confirmed_outcomes | 500/500 |
| questions_answered | 498/500 |
| status_from_raw_reports | 500/500 |
| test_design | 499/500 |
| test_feasibility | 498/500 |
| test_proposal_complete | 500/500 |
| text_ids_visible | 500/500 |

Verdicts are computed by code (no model) from the output row, the run trace and the raw dataset.
FAIL = a hard rule broken; WARN = weaker signal worth a look; PASS = no issue found.

| Case | Verdict | Source | Calls | Tools | Reviews | Issues |
| --- | --- | --- | ---: | --- | ---: | --- |
| case_36 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_37 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_98: no checked media duration or video segment for the claimed timestamp; ad_98: independently review whether the cited creative detail supports the recommendation |
| case_38 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_41 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_41: verify the remaining arm metrics and statuses in the finding |
| case_43 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_44 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_46 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_47 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_61: independently review whether the cited creative detail supports the recommendation |
| case_48 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ab-test_48: verify the remaining arm metrics and statuses in the finding |
| case_49 | PASS | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_50 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_143: independently review whether the cited creative detail supports the recommendation; ad_01: independently review whether the cited creative detail supports the recommendation |
| case_52 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_71: independently review whether the cited creative detail supports the recommendation; ad_167: independently review whether the cited creative detail supports the recommendation; ab-test_52: claimed 8.33% does not match arm_02 (it is given for a single delivery; verify it); ab-test_52: verify the remaining arm metrics and statuses in the finding |
| case_54 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_55 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_57 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_58 | WARN | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_58: verify the remaining arm metrics and statuses in the finding |
| case_59 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_60 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_71: independently review whether the cited creative detail supports the recommendation; ad_71: independently review whether the cited creative detail supports the recommendation |
| case_61 | PASS | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_62 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_63 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_64 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_132: independently review whether the cited creative detail supports the recommendation; ad_132: independently review whether the cited creative detail supports the recommendation |
| case_65 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_67 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_68 | PASS | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_70 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_71 | WARN | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_200: independently review whether the cited creative detail supports the recommendation; ad_200: independently review whether the cited creative detail supports the recommendation |
| case_72 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_73 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_74 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_75 | WARN | agent | 4 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_54: independently review whether the cited creative detail supports the recommendation |
| case_76 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_77 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ab-test_77: verify the remaining arm metrics and statuses in the finding |
| case_78 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_219: independently review whether the cited creative detail supports the recommendation; ad_219: independently review whether the cited creative detail supports the recommendation; ab-test_78: verify the remaining arm metrics and statuses in the finding |
| case_80 | WARN | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_80: verify the remaining arm metrics and statuses in the finding; the question asks for a creative detail ('creative edit') but no creative recommendation was given |
| case_81 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_82 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_136: independently review whether the cited creative detail supports the recommendation; ad_135: independently review whether the cited creative detail supports the recommendation |
| case_83 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_75: independently review whether the cited creative detail supports the recommendation |
| case_85 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_85: verify the remaining arm metrics and statuses in the finding; the question asks for a creative detail ('creative edit') but no creative recommendation was given |
| case_86 | WARN | agent | 5 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_208: independently review whether the cited creative detail supports the recommendation; ad_208: independently review whether the cited creative detail supports the recommendation |
| case_87 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_88 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_89 | WARN | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 2 | ad_153: independently review whether the cited creative detail supports the recommendation; ab-test_89: verify the remaining arm metrics and statuses in the finding; ab-test_89: explicitly state which results are still unconfirmed for arm_02 |
| case_90 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_91 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ad_58: independently review whether the cited creative detail supports the recommendation; Verify that the request states a result deadline before reporting fits_deadline |
| case_93 | WARN | agent | 4 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_214: independently review whether the cited creative detail supports the recommendation; ad_215: independently review whether the cited creative detail supports the recommendation |
| case_94 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_99 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_100 | WARN | agent | 9 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_127: independently review whether the cited creative detail supports the recommendation |
| case_101 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_102 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_103 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_55: independently review whether the cited creative detail supports the recommendation; ad_55: independently review whether the cited creative detail supports the recommendation |
| case_106 | WARN | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_117: independently review whether the cited creative detail supports the recommendation |
| case_107 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_156: independently review whether the cited creative detail supports the recommendation; ad_156: independently review whether the cited creative detail supports the recommendation |
| case_109 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_58: independently review whether the cited creative detail supports the recommendation |
| case_111 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_112 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_113 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_114 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_115 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_116 | PASS | agent | 3 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_117 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_118 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_119 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_121 | WARN | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_92: independently review whether the cited creative detail supports the recommendation |
| case_122 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_102: independently review whether the cited creative detail supports the recommendation |
| case_123 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_123: verify the remaining arm metrics and statuses in the finding |
| case_124 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_113: independently review whether the cited creative detail supports the recommendation; ad_113: independently review whether the cited creative detail supports the recommendation |
| case_126 | PASS | agent | 12 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_127 | WARN | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_196: independently review whether the cited creative detail supports the recommendation; ad_197: independently review whether the cited creative detail supports the recommendation; ab-test_127: verify the remaining arm metrics and statuses in the finding |
| case_128 | WARN | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 3 | ad_145: independently review whether the cited creative detail supports the recommendation; ab-test_128: verify the remaining arm metrics and statuses in the finding |
| case_129 | PASS | agent | 5 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_131 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_10: independently review whether the cited creative detail supports the recommendation |
| case_132 | WARN | agent | 4 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_09: independently review whether the cited creative detail supports the recommendation |
| case_133 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_134 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ab-test_134: verify the remaining arm metrics and statuses in the finding |
| case_135 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_138 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_21: independently review whether the cited creative detail supports the recommendation; ad_21: independently review whether the cited creative detail supports the recommendation |
| case_139 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_140 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_113: independently review whether the cited creative detail supports the recommendation |
| case_141 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_142 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_143 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_114: independently review whether the cited creative detail supports the recommendation |
| case_145 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_147 | PASS | agent | 3 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_148 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_149 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_150 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_151 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_152 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_153 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_54: independently review whether the cited creative detail supports the recommendation; ad_160: independently review whether the cited creative detail supports the recommendation |
| case_155 | PASS | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_156 | PASS | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_157 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_158 | PASS | agent | 9 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_160 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_161 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_92: independently review whether the cited creative detail supports the recommendation |
| case_162 | WARN | agent | 4 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_75: independently review whether the cited creative detail supports the recommendation; ad_75: independently review whether the cited creative detail supports the recommendation; ad_75: independently review whether the cited creative detail supports the recommendation |
| case_164 | PASS | agent | 3 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_165 | WARN | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_136: independently review whether the cited creative detail supports the recommendation |
| case_166 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_166: verify the remaining arm metrics and statuses in the finding |
| case_168 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_28: no checked media duration or video segment for the claimed timestamp; ad_28: independently review whether the cited creative detail supports the recommendation |
| case_169 | PASS | agent | 8 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_170 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_171 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_68: independently review whether the cited creative detail supports the recommendation |
| case_172 | WARN | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_75: independently review whether the cited creative detail supports the recommendation; ad_75: independently review whether the cited creative detail supports the recommendation |
| case_173 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_175 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_176 | WARN | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_44: no checked media duration or video segment for the claimed timestamp |
| case_177 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_178 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_179 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_180 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_182 | WARN | agent | 5 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_54: independently review whether the cited creative detail supports the recommendation |
| case_183 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_184 | WARN | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_169: independently review whether the cited creative detail supports the recommendation |
| case_188 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_34: independently review whether the cited creative detail supports the recommendation; ad_33: independently review whether the cited creative detail supports the recommendation |
| case_189 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_190 | PASS | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_191 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_192 | WARN | agent | 12 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_200: independently review whether the cited creative detail supports the recommendation; ad_201: independently review whether the cited creative detail supports the recommendation |
| case_193 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_105: independently review whether the cited creative detail supports the recommendation |
| case_195 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_127: independently review whether the cited creative detail supports the recommendation |
| case_196 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_197 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_198 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_199 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_200 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_200: verify the remaining arm metrics and statuses in the finding |
| case_201 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_41: creative recommendation needs a specific reference for review |
| case_202 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_205 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_207 | PASS | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_208 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_209 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_210 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_211 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_212 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_213 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_214 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_215 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_216 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_195: independently review whether the cited creative detail supports the recommendation; ad_194: independently review whether the cited creative detail supports the recommendation |
| case_217 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_218 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_219 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_221 | WARN | agent | 10 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_139: independently review whether the cited creative detail supports the recommendation; allocation differs from the baseline but no constraint was recorded to justify it |
| case_222 | WARN | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | ab-test_222: verify the remaining arm metrics and statuses in the finding |
| case_224 | PASS | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_225 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_226 | PASS | agent | 4 | calculate, read_skill, submit_plan | 1 | - |
| case_227 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_228 | WARN | agent | 9 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_199: independently review whether the cited creative detail supports the recommendation; ad_198: independently review whether the cited creative detail supports the recommendation; ab-test_228: verify the remaining arm metrics and statuses in the finding; allocation differs from the baseline but no constraint was recorded to justify it |
| case_229 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_231 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_25: independently review whether the cited creative detail supports the recommendation |
| case_232 | PASS | agent | 5 | get_media_notes, read_skill, run_allocation, submit_plan, view_media | 2 | - |
| case_233 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_28: independently review whether the cited creative detail supports the recommendation |
| case_234 | PASS | agent | 4 | calculate, read_skill, submit_plan | 1 | - |
| case_235 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_236 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_13: independently review whether the cited creative detail supports the recommendation |
| case_237 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_23: independently review whether the cited creative detail supports the recommendation |
| case_238 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_240 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_241 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_211: independently review whether the cited creative detail supports the recommendation; ad_210: independently review whether the cited creative detail supports the recommendation |
| case_242 | PASS | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_243 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_244 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_245 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_246 | WARN | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_206: independently review whether the cited creative detail supports the recommendation; ad_207: independently review whether the cited creative detail supports the recommendation; ad_206: independently review whether the cited creative detail supports the recommendation |
| case_247 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_249 | WARN | agent | 10 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ab-test_249: verify the remaining arm metrics and statuses in the finding |
| case_250 | PASS | agent | 5 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_251 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_251: verify the remaining arm metrics and statuses in the finding |
| case_253 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_254 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_255 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_256 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_86: independently review whether the cited creative detail supports the recommendation |
| case_257 | WARN | agent | 7 | get_media_notes, read_skill, run_allocation, submit_plan, view_media | 2 | ad_63: independently review whether the cited creative detail supports the recommendation |
| case_258 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_108: independently review whether the cited creative detail supports the recommendation |
| case_260 | PASS | agent | 6 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_261 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_263 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_264 | PASS | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_265 | WARN | agent | 3 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_34: independently review whether the cited creative detail supports the recommendation |
| case_266 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_267 | PASS | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_268 | WARN | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_202: independently review whether the cited creative detail supports the recommendation; ad_203: independently review whether the cited creative detail supports the recommendation; ab-test_268: verify the remaining arm metrics and statuses in the finding; allocation differs from the baseline but no constraint was recorded to justify it |
| case_270 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_272 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_273 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_274 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_275 | PASS | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_276 | PASS | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_277 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_281 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_135: independently review whether the cited creative detail supports the recommendation |
| case_282 | PASS | agent | 8 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_283 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan, view_media | 3 | ad_44: no checked media duration or video segment for the claimed timestamp |
| case_285 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_287 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_288 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_289 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_290 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_291 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_293 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_294 | WARN | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | ad_152: independently review whether the cited creative detail supports the recommendation; ab-test_294: verify the remaining arm metrics and statuses in the finding |
| case_295 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_296 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_297 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_298 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_299 | WARN | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_135: independently review whether the cited creative detail supports the recommendation |
| case_300 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_109: independently review whether the cited creative detail supports the recommendation |
| case_302 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_302: verify the remaining arm metrics and statuses in the finding |
| case_303 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_33: independently review whether the cited creative detail supports the recommendation; ad_33: independently review whether the cited creative detail supports the recommendation; ad_33: independently review whether the cited creative detail supports the recommendation |
| case_304 | WARN | agent | 10 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_124: independently review whether the cited creative detail supports the recommendation; ad_182: independently review whether the cited creative detail supports the recommendation |
| case_305 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ab-test_305: verify the remaining arm metrics and statuses in the finding |
| case_306 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_307 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_308 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_309 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_311 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_312 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_313 | PASS | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_314 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_315 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_316 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_317 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_318 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_318: verify the remaining arm metrics and statuses in the finding; ab-test_318: check whether the recorded assignment (Arm A drew its control group at random from “Phone owners checking an upgrade trade-in estimate”. Apple ran this ad in California on 2026-10-23., Arm B received a randomized share of “Phone owners checking an upgrade trade-in estimate”. Apple ran this ad in California on 2026-10-23.) supports the causal claim |
| case_319 | PASS | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_320 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_117: independently review whether the cited creative detail supports the recommendation |
| case_322 | PASS | agent | 3 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_323 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_05: independently review whether the cited creative detail supports the recommendation |
| case_325 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_326 | PASS | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_327 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_328 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_117: independently review whether the cited creative detail supports the recommendation |
| case_329 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_71: independently review whether the cited creative detail supports the recommendation |
| case_330 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_331 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_332 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_47: independently review whether the cited creative detail supports the recommendation |
| case_333 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_334 | WARN | agent | 3 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_23: independently review whether the cited creative detail supports the recommendation |
| case_335 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_336 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_337 | WARN | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 3 | ab-test_337: verify the remaining arm metrics and statuses in the finding |
| case_339 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_340 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_342 | PASS | agent | 3 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_343 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_346 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_347 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_348 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_349 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_350 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_351 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_352 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_28: independently review whether the cited creative detail supports the recommendation |
| case_353 | WARN | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_108: independently review whether the cited creative detail supports the recommendation |
| case_354 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_355 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_355: verify the remaining arm metrics and statuses in the finding |
| case_358 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_140: independently review whether the cited creative detail supports the recommendation |
| case_359 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_360 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_68: independently review whether the cited creative detail supports the recommendation |
| case_361 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_362 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_364 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_365 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_366 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_28: independently review whether the cited creative detail supports the recommendation |
| case_367 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_370 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_371 | PASS | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_372 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_374 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_375 | WARN | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_114: independently review whether the cited creative detail supports the recommendation |
| case_376 | WARN | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_205: independently review whether the cited creative detail supports the recommendation; ad_204: independently review whether the cited creative detail supports the recommendation; ad_205: independently review whether the cited creative detail supports the recommendation; ab-test_376: verify the remaining arm metrics and statuses in the finding |
| case_377 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_378 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_379 | WARN | agent | 12 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_207: independently review whether the cited creative detail supports the recommendation; ad_206: independently review whether the cited creative detail supports the recommendation; ad_207: independently review whether the cited creative detail supports the recommendation |
| case_380 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_382 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_383 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_86: independently review whether the cited creative detail supports the recommendation; ad_86: independently review whether the cited creative detail supports the recommendation |
| case_384 | PASS | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | - |
| case_385 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_386 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_387 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_388 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_389 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_390 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_391 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_221: independently review whether the cited creative detail supports the recommendation; ad_221: independently review whether the cited creative detail supports the recommendation; ab-test_391: verify the remaining arm metrics and statuses in the finding |
| case_392 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_25: independently review whether the cited creative detail supports the recommendation |
| case_393 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_144: independently review whether the cited creative detail supports the recommendation |
| case_394 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_193: independently review whether the cited creative detail supports the recommendation; ad_193: independently review whether the cited creative detail supports the recommendation; ad_192: independently review whether the cited creative detail supports the recommendation; ab-test_394: verify the remaining arm metrics and statuses in the finding |
| case_395 | PASS | agent | 3 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_396 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_397 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_209: independently review whether the cited creative detail supports the recommendation; ad_208: independently review whether the cited creative detail supports the recommendation |
| case_398 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_399 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ad_123: independently review whether the cited creative detail supports the recommendation; ab-test_399: verify the remaining arm metrics and statuses in the finding |
| case_400 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_401 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_47: independently review whether the cited creative detail supports the recommendation |
| case_402 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_404 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_67: independently review whether the cited creative detail supports the recommendation; ad_68: independently review whether the cited creative detail supports the recommendation |
| case_406 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_113: independently review whether the cited creative detail supports the recommendation |
| case_407 | WARN | agent | 10 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_51: independently review whether the cited creative detail supports the recommendation; ad_51: independently review whether the cited creative detail supports the recommendation; allocation differs from the baseline but no constraint was recorded to justify it |
| case_408 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_114: independently review whether the cited creative detail supports the recommendation |
| case_409 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ab-test_409: verify the remaining arm metrics and statuses in the finding |
| case_411 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_411: verify the remaining arm metrics and statuses in the finding |
| case_412 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_413 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_414 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan, view_media | 2 | ad_92: independently review whether the cited creative detail supports the recommendation; ad_219: independently review whether the cited creative detail supports the recommendation |
| case_415 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 2 | ab-test_415: verify the remaining arm metrics and statuses in the finding |
| case_416 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_177: independently review whether the cited creative detail supports the recommendation |
| case_417 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_24: independently review whether the cited creative detail supports the recommendation |
| case_418 | PASS | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_419 | PASS | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_421 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_422 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_423 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_424 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_425 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_426 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_22: independently review whether the cited creative detail supports the recommendation |
| case_427 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_427: verify the remaining arm metrics and statuses in the finding |
| case_429 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_430 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan, view_media | 2 | ad_67: independently review whether the cited creative detail supports the recommendation |
| case_431 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_432 | WARN | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_23: independently review whether the cited creative detail supports the recommendation |
| case_433 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_149: independently review whether the cited creative detail supports the recommendation |
| case_434 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_435 | WARN | agent | 9 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_221: independently review whether the cited creative detail supports the recommendation; Proposed test 2: make the substitution_rate comparison operator explicit |
| case_436 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_437 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ab-test_437: verify the remaining arm metrics and statuses in the finding |
| case_438 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_163: independently review whether the cited creative detail supports the recommendation |
| case_440 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_441 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_442 | PASS | agent | 8 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_443 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_444 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_86: independently review whether the cited creative detail supports the recommendation |
| case_446 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_102: independently review whether the cited creative detail supports the recommendation |
| case_447 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_448 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_449 | PASS | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_450 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_451 | PASS | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_452 | PASS | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_453 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_454 | WARN | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_214: independently review whether the cited creative detail supports the recommendation |
| case_455 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_456 | WARN | agent | 12 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_195: quoted text 'Quick Share' is in the media notes but not at the cited moment; ab-test_456: claimed 34.8% does not match arm_02 (it is given for a single delivery; verify it); allocation differs from the baseline but no constraint was recorded to justify it |
| case_457 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_71: independently review whether the cited creative detail supports the recommendation |
| case_458 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_159: independently review whether the cited creative detail supports the recommendation; ab-test_458: verify the remaining arm metrics and statuses in the finding |
| case_459 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_460 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_461 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_462 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_463 | PASS | agent | 5 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_464 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_465 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_466 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_467 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_468 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_469 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_470 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_471 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_472 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_473 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_474 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_474: verify the remaining arm metrics and statuses in the finding |
| case_477 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_479 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_480 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_481 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_482 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_483 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_484 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_485 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_486 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ad_165: independently review whether the cited creative detail supports the recommendation |
| case_487 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 2 | - |
| case_488 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_490 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ad_75: independently review whether the cited creative detail supports the recommendation |
| case_491 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_492 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_494 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_09: independently review whether the cited creative detail supports the recommendation |
| case_495 | PASS | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_497 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_498 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_499 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_500 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_140: independently review whether the cited creative detail supports the recommendation |
| case_501 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_501: verify the remaining arm metrics and statuses in the finding |
| case_502 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_503 | WARN | agent | 9 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_186: independently review whether the cited creative detail supports the recommendation; ad_185: independently review whether the cited creative detail supports the recommendation; ab-test_503: verify the remaining arm metrics and statuses in the finding |
| case_505 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_507 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_510 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_512 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_513 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_101: independently review whether the cited creative detail supports the recommendation |
| case_514 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_515 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_71: independently review whether the cited creative detail supports the recommendation; ad_71: independently review whether the cited creative detail supports the recommendation |
| case_516 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_11: independently review whether the cited creative detail supports the recommendation |
| case_517 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_518 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_519 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_520 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_521 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_522 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_523 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_86: independently review whether the cited creative detail supports the recommendation; allocation differs from the baseline but no constraint was recorded to justify it |
| case_525 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ad_108: independently review whether the cited creative detail supports the recommendation |
| case_526 | WARN | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_97: no checked media duration or video segment for the claimed timestamp; ad_97: independently review whether the cited creative detail supports the recommendation |
| case_528 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_529 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_93: independently review whether the cited creative detail supports the recommendation |
| case_531 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_531: verify the remaining arm metrics and statuses in the finding |
| case_532 | WARN | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | allocation differs from the baseline but no constraint was recorded to justify it |
| case_533 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_42: independently review whether the cited creative detail supports the recommendation |
| case_534 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_535 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_536 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_204: independently review whether the cited creative detail supports the recommendation; ab-test_536: verify the remaining arm metrics and statuses in the finding |
| case_537 | PASS | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_538 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_539 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_539: verify the remaining arm metrics and statuses in the finding |
| case_541 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | ad_187: independently review whether the cited creative detail supports the recommendation; ab-test_541: verify the remaining arm metrics and statuses in the finding |
| case_542 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_543 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_544 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_545 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_546 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_29: independently review whether the cited creative detail supports the recommendation; ad_28: independently review whether the cited creative detail supports the recommendation |
| case_547 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_548 | WARN | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_113: independently review whether the cited creative detail supports the recommendation; ad_113: independently review whether the cited creative detail supports the recommendation |
| case_550 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_550: verify the remaining arm metrics and statuses in the finding |
| case_551 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_552 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_553 | WARN | agent | 6 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_139: independently review whether the cited creative detail supports the recommendation |
| case_554 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_555 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_556 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_557 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_559 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_561 | WARN | agent | 8 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_166: independently review whether the cited creative detail supports the recommendation; ab-test_561: verify the remaining arm metrics and statuses in the finding |
| case_562 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_565 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ab-test_565: verify the remaining arm metrics and statuses in the finding |
| case_567 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_568 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_569 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_570 | PASS | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_571 | WARN | agent | 7 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_21: independently review whether the cited creative detail supports the recommendation; ad_22: independently review whether the cited creative detail supports the recommendation |
| case_572 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_573 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_574 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_575 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_34: independently review whether the cited creative detail supports the recommendation |
| case_576 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_577 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_578 | PASS | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | - |
| case_579 | WARN | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_211: quoted text 'for Financial Services' is in the media notes but not at the cited moment; ad_211: quoted text 'for Financial Services' is in the media notes but not at the cited moment; ab-test_579: verify the remaining arm metrics and statuses in the finding |
| case_580 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_581 | WARN | agent | 7 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_67: independently review whether the cited creative detail supports the recommendation |
| case_582 | WARN | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_71: independently review whether the cited creative detail supports the recommendation |
| case_584 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_42: independently review whether the cited creative detail supports the recommendation |
| case_585 | PASS | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_586 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_587 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_588 | WARN | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_219: independently review whether the cited creative detail supports the recommendation; ad_218: independently review whether the cited creative detail supports the recommendation; ad_218: independently review whether the cited creative detail supports the recommendation; ab-test_588: verify the remaining arm metrics and statuses in the finding |
| case_589 | PASS | agent | 4 | read_skill, run_allocation, submit_plan | 1 | - |
| case_590 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_591 | PASS | agent | 3 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_592 | WARN | agent | 8 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_75: independently review whether the cited creative detail supports the recommendation; ad_75: independently review whether the cited creative detail supports the recommendation; Verify that the request states a result deadline before reporting fits_deadline |
| case_593 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_595 | WARN | agent | 8 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_71: independently review whether the cited creative detail supports the recommendation; ad_71: independently review whether the cited creative detail supports the recommendation |
| case_596 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_41: independently review whether the cited creative detail supports the recommendation; ab-test_596: verify the remaining arm metrics and statuses in the finding |
| case_597 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_598 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_33: independently review whether the cited creative detail supports the recommendation |
| case_599 | PASS | agent | 6 | get_media_notes, read_skill, run_allocation, submit_plan | 2 | - |
| case_600 | WARN | agent | 5 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_64: independently review whether the cited creative detail supports the recommendation |
| case_601 | PASS | agent | 5 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_602 | PASS | agent | 7 | calculate, read_skill, run_allocation, submit_plan | 2 | - |
| case_603 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_604 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_71: independently review whether the cited creative detail supports the recommendation |
| case_605 | WARN | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_68: independently review whether the cited creative detail supports the recommendation |
| case_606 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_607 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_608 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_609 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_610 | WARN | agent | 9 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_123: independently review whether the cited creative detail supports the recommendation |
| case_611 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_612 | WARN | agent | 11 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 3 | ad_197: independently review whether the cited creative detail supports the recommendation; ad_196: independently review whether the cited creative detail supports the recommendation; ad_197: independently review whether the cited creative detail supports the recommendation; ab-test_612: verify the remaining arm metrics and statuses in the finding |
| case_613 | WARN | agent | 7 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 2 | ad_180: independently review whether the cited creative detail supports the recommendation |
| case_614 | WARN | agent | 12 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_21: independently review whether the cited creative detail supports the recommendation; ad_21: independently review whether the cited creative detail supports the recommendation |
| case_617 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_618 | WARN | agent | 6 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | ad_42: independently review whether the cited creative detail supports the recommendation |
| case_619 | PASS | agent | 3 | read_skill, run_allocation, submit_plan | 1 | - |
| case_620 | PASS | agent | 4 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_621 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_622 | PASS | agent | 3 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_624 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_625 | PASS | agent | 6 | get_media_notes, read_skill, run_allocation, submit_plan, view_media | 2 | - |
| case_626 | PASS | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_627 | WARN | agent | 10 | calculate, get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_203: independently review whether the cited creative detail supports the recommendation; ad_203: independently review whether the cited creative detail supports the recommendation |
| case_628 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ad_81: independently review whether the cited creative detail supports the recommendation |
| case_629 | PASS | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_631 | PASS | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | - |
| case_632 | PASS | agent | 5 | calculate, get_media_notes, read_skill, run_allocation, submit_plan | 3 | - |
| case_634 | PASS | agent | 4 | get_media_notes, read_skill, run_allocation, submit_plan | 1 | - |
| case_635 | PASS | agent | 5 | calculate, read_skill, run_allocation, submit_plan | 1 | - |
| case_638 | WARN | agent | 5 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ad_71: independently review whether the cited creative detail supports the recommendation |
| case_639 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 2 | ab-test_639: verify the remaining arm metrics and statuses in the finding |
| case_640 | WARN | agent | 6 | get_media_notes, read_skill, record_media_finding, run_allocation, submit_plan, view_media | 1 | ab-test_640: verify the remaining arm metrics and statuses in the finding |
| case_641 | WARN | agent | 4 | calculate, read_skill, run_allocation, submit_plan | 2 | ab-test_641: verify the remaining arm metrics and statuses in the finding |
| case_642 | WARN | agent | 9 | calculate, read_skill, run_allocation, submit_plan | 1 | ab-test_642: verify the remaining arm metrics and statuses in the finding |
| case_643 | WARN | agent | 6 | calculate, read_skill, run_allocation, submit_plan | 2 | ab-test_643: verify the remaining arm metrics and statuses in the finding |

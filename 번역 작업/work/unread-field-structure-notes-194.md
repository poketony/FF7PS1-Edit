# 미추출85개의원본구조대조 — 194차준비기록

168에서HYOU14/M_ENDO 두개를확인한범위를이번에85개전체의세장으로넓혔다.85×3=255payload를rb로읽어각원본LBA·길이·SHA256·선두64바이트·전체원시hex·기존해독기결과를작업폴더JSON에기록했다.원본BIN메타데이터는전후같고원본/파이프라인은수정하지않았다.

모든payload의ISO디렉터리길이는2048바이트다.각같은이름의파일은세장모두바이트가같다.첫장85개를묶으면실제고유payload는18종이다.기존해독기성공0,실패255건이다.216건index out of range,27건not a field LZSS stream,6건bytearray index out of range,6건invalid map section pointers를재현했다.원본summary의file_sizes두값은JP/KR길이지장별길이배열이아니다.

27payload,즉9필드가파일명과일치하는ASCII선두태그를갖는다.나머지76필드가모두같은구조라고추론하지않는다.많은WM/BLACKBG/DUMMY가동일바이트이지만이것만으로게임에서호출되지않거나대사가0개라는결론을내리지않았다.파일명M_ENDO나FSHIP26만으로실제엔딩/비공정대사를복원하지도않는다.

이번검사는바이너리구조확인이지일본어대사정독이나추출복구가아니다.85개는여전히일반필드문자열로미해독인범위로남기며필드13118분모나번역초안고유ID수에는변경이없다.원본을직접읽었다는기록과대사를읽었다는기록을구별한다.원시구조의용도·실제진입가능성은후속확인점이다.ROM빌드/게임실행없음.

파일명태그일치9개: BLIN69_2.DAT, CONVIL_3.DAT, FSHIP_26.DAT, HYOU14.DAT, JUNMON.DAT, M_ENDO.DAT, PASS.DAT, Q_5.DAT, SUBIN_4.DAT

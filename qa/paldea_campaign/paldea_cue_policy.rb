# frozen_string_literal: true
# Original SV cue references, not paths to distributed audio or a player hook.
# Porters bind these symbol IDs to approved in-game OGG files and hashes.
module PaldeaCuePolicy
  FIELD={
    8000=>4, 8001=>26, 8002=>28, 8004=>225, 8005=>226, 8006=>213,
    8009=>221, 8010=>310, 8011=>303, 8027=>3, 8028=>9, 8031=>32,
    8033=>314, 8034=>209, 8036=>307, 8038=>231, 8051=>409, 8057=>618,
    8063=>504, 8080=>519, 8081=>530, 8082=>533, 8083=>535, 8084=>606,
    8085=>610, 8086=>601,
  }.merge((8012..8017).to_h { |i| [i,20] })
   .merge((8018..8020).to_h { |i| [i,207] })
   .merge((8021..8022).to_h { |i| [i,223] })
   .merge({8023=>229,8024=>301,8025=>309,8026=>301})
   .merge((8064..8077).to_h { |i| [i,506] })
   .freeze
  SCENE={
    guided_grotto:[8029,15], player_dorm:[8031,35], league_interview:[8033,312],
    zero_crater_party:[8050,408], zero_lab_protocol:[8056,417],
    the_way_home:[8002,422], blueberry_dorm:[8089,604],
  }.freeze
  ROLE={
    nemona:[7,[8000,8012,8028]], champion_nemona:[319,[8002]],
    guided_grotto:[16,[8029]], arven:[19,[8028,8030]],
    gym_leader:[204,[8003,8004,8005,8006,8009,8010,8011,8041]],
    titan:[215,[8014,8018,8023,8034,8036]], standard_trainer:[39,(8000..8062)],
    star_guard:[31,[8018,8021,8025,8026,8038,8058,8059,8060,8061,8062]],
    star_boss:[237,(8058..8062)], elite_four:[315,[8033]], top_champion:[316,[8033]],
    clavell:[401,[8002,8031]], penny:[403,[8002]], zero_professor:[414,[8056]],
    zero_protocol:[419,[8056]], carmine:[503,(8063..8081)], kieran:[505,(8063..8080)],
    kieran_final:[524,(8063..8080)], loyal_three:[523,(8063..8080)], ogerpon:[525,(8063..8080)],
    academy_trainer:[537,(8081..8091)], bb_elite_four:[611,(8081..8091)],
    champion_kieran:[615,(8081..8091)], terapagos:[620,[8057]],
    terapagos_rampage:[623,[8057]],
  }.freeze
  WILD={
    8000=>10,8028=>10,8029=>10,8051=>410
  }.merge((8012..8017).to_h { |i| [i,21] })
   .merge((8018..8020).to_h { |i| [i,208] })
   .merge((8021..8023).to_h { |i| [i,224] })
   .merge((8024..8026).to_h { |i| [i,302] })
   .merge((8064..8077).to_h { |i| [i,507] })
   .merge((8082..8085).to_h { |i| [i,534] })
   .freeze

  def self.cue(map_id:, kind:, role: nil, explicit: nil, available:)
    # nil is native fallthrough. Explicit silence can be represented by :mute
    # and any non-nil explicit setting, including an empty string, must survive.
    return [:stock,nil] unless map_id.is_a?(Integer) && (8000..8999).cover?(map_id)
    return [:explicit,explicit] unless explicit.nil?
    num=case kind
        when :field
          if role
            s=SCENE[role]
            s && s[0]==map_id ? s[1] : nil
          else
            FIELD[map_id]
          end
        when :wild
          role.nil? ? WILD[map_id] : nil
        when :trainer, :owned_battle
          if role
            s=ROLE[role]
            s && s[1].include?(map_id) ? s[0] : nil
          end
        end
    return [:stock,nil] unless num
    id="SV%03d" % num
    return [:missing_asset,id] unless available.call(id)==true
    [:use,id]
  end
end

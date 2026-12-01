# Directly loads the project policy predicates, not the game or its save.
module Compiler
  def self.main; end
end
require_relative "../scripts/battle_polish/Story"
require_relative "../scripts/battle_polish/Campaign"

module KalosAuthoredGymPolicyTest
  class World < PokemonGlobalMetadata
    attr_accessor :blue_regions
  end
  Trainer = Struct.new(:name,:trainer_type)
  # Explicit expected contracts from actual authored PBS producers.
  GYMS = {
    Viola: :BLUE_KALOS_VIOLA, Grant: :BLUE_KALOS_GRANT,
    Korrina: :BLUE_KALOS_SHALOUR_LEADER, Ramos: :BLUE_KALOS_RAMOS_LEADER,
    Clemont: :BLUE_KALOS_PRISM_LEADER, Valerie: :BLUE_KALOS_VALERIE_LEADER,
    Olympia: :BLUE_KALOS_OLYMPIA_LEADER, Wulfric: :BLUE_KALOS_WULFRIC_LEADER
  }.freeze
  ROOT = File.expand_path("..",__dir__)
  PRODUCERS = %w[
    kalos_opening_battle_data kalos_cyllage kalos_shalour_gym kalos_coumarine_gym
    kalos_prism_tower kalos_laverre_gym kalos_anistar kalos_snowbelle_gym
  ].freeze

  def self.check(ok,why)
    raise why unless ok
  end

  def self.run
    $PokemonGlobal=World.new
    $PokemonGlobal.blue_regions={"current"=>"KALOS"}
    GYMS.to_a.zip(PRODUCERS).each do |(name,type),file|
      real=File.read(File.join(ROOT,"scripts","regions",file+".py"),encoding:"UTF-8")
      check(real.include?("[#{type},#{name},0]"),"No exact authored source: #{type}")
      a=Trainer.new("localized label",type)
      check(BlueStory.kalos_authored_gym_type?(type),"Kalos catalog lost #{type}")
      check(BlueCampaign.boss?(a) && BlueStory.regional_first_boss?([a]),"Kalos Gym not classified: #{type}")
      BlueStory.with_regional_full_power do
        check(BlueCampaign.boss?(a) && !BlueStory.regional_first_boss?([a]),"Full Power incorrectly exempt: #{type}")
      end
      check(BlueStory.regional_first_boss?([a]),"Full Power context leaked: #{type}")
    end
    %i[BLUE_KALOS_OPENING_TRAINER BLUE_KALOS_KORRINA_ROUTE
       BLUE_KALOS_VIOLA_PREVIEW BLUE_KALOS_GRANT_EXTRA BLUE_OTHER_VIOLA].each do |type|
      a=Trainer.new("Viola",type)
      check(!BlueStory.kalos_authored_gym_type?(type) && !BlueCampaign.boss?(a) &&
            !BlueStory.regional_first_boss?([a]),"Overbroad Kalos match: #{type}")
    end
    rival=Trainer.new("Calem",:BLUE_KALOS_RIVAL)
    check(!BlueStory.kalos_authored_gym_type?(rival.trainer_type) &&
          BlueCampaign.boss?(rival) && !BlueStory.regional_first_boss?([rival]),"Old rival policy changed")
    outside=Trainer.new("Brock",:BLUE_KANTO_LEADER_BROCK)
    %w[KANTO HOENN DECADES].each do |region|
      $PokemonGlobal.blue_regions={"current"=>region}
      viola=Trainer.new("Viola",:BLUE_KALOS_VIOLA)
      check(!BlueCampaign.boss?(viola) && !BlueStory.regional_first_boss?([viola]),"Kalos rule leaked to #{region}")
      expected=region!="DECADES"
      check(BlueCampaign.boss?(outside) && BlueStory.regional_first_boss?([outside])==expected,
            "Preexisting type behavior changed in #{region}")
    end
    puts "KALOS_GYM_POLICY:8 exact Gym identifiers; route/rival/other regions unchanged; Full Power not exempt"
  end
end

KalosAuthoredGymPolicyTest.run

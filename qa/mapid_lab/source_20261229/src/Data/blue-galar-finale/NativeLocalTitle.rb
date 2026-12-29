# encoding: UTF-8
# Native Galar championship persistence: separate from the 8-badge registry.
# Native BlueRegions.complete_league(state,"GALAR") stores league only.
# Installed RegionsData.rb contains no league/champion badge milestone. Do not
# extend or overwrite BlueRegionData::REGISTRY, native badges or global flags.
module MapIDGalarFinale
  module NativeLocalTitle
    KEY=:@mapid_galar_champion_title_v1
    BADGES=%w[GRASS WATER FIRE FIGHTING_GHOST FAIRY ROCK_ICE DARK DRAGON].freeze
    def self.leon_receipt(global,owner)
      s=global&&global.instance_variable_get(MapIDGalarFinale::STATE)
      return nil unless s.is_a?(Hash) && s[:owner]==owner && s[:done].is_a?(Hash) && s[:done][:leon]==true
      r=s[:receipts] && s[:receipts][:leon]
      return nil unless r.is_a?(Hash) && r[:owner]==owner && r[:action]==:leon && r[:kind]==:trainer &&
        r[:native]==true && r[:role]==:wyndon_arena && r[:result]==:win && r[:decision]==1 &&
        r[:enemy_names]==["Leon"] && r[:team_key]=="leon_#{s[:starter].to_s.downcase}"
      r
    end
    def self.owned?(global,owner)
      r=leon_receipt(global,owner)
      title=global && global.instance_variable_get(KEY)
      state=global && global.blue_regions
      return false unless state.is_a?(Hash) && state["leagues"].is_a?(Array) && state["leagues"].include?("GALAR")
      !!(r && title.is_a?(Hash) && title[:schema]==1 && title[:owner]==owner &&
        title[:region]=="GALAR" && title[:title]=="GALAR_CHAMPION" && title[:battle]==r[:team_key])
    end
    def self.award(global,owner)
      return false unless global && owner.is_a?(Integer)
      r=leon_receipt(global,owner);return false unless r
      state=global.blue_regions
      return false unless state.is_a?(Hash) && state["current"]=="GALAR" &&
        BlueRegions.info("GALAR")["milestones"]==BADGES &&
        BlueRegions.local_achievements(state,"GALAR").sort==BADGES.sort
      return owned?(global,owner) if global.instance_variable_defined?(KEY)
      return false unless state["leagues"].is_a?(Array)
      unless state["leagues"].include?("GALAR")
        return false unless BlueRegions.complete_league(state,"GALAR")==true
      end
      return false unless state["leagues"].count("GALAR")==1
      global.instance_variable_set(KEY,{schema:1,owner:owner,region:"GALAR",title:"GALAR_CHAMPION",battle:r[:team_key]})
      owned?(global,owner)
    end
  end
  def self.champion_owned?(global=$PokemonGlobal,owner=$player&.id)
    NativeLocalTitle.owned?(global,owner)
  end
end

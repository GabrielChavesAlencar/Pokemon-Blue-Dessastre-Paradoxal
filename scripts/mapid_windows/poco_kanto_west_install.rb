# Native post-load rules for the verified Windows Kanto west/south delta.
module BlueWindowsPocoKanto
  IDS = [650,651,652].freeze
  SEAL = "BLUE_WINDOWS_POCO_KANTO_V6".freeze

  def self.admitted?(idx)
    idx.is_a?(Hash) && IDS.all? { |id| idx.key?(id) && pbRgssExists?(sprintf("Data/Map%03d.rxdata",id)) } &&
      File.file?("Data/blue-windows-poco-kanto.txt") && File.binread("Data/blue-windows-poco-kanto.txt").strip==SEAL
  end

  module PreservePrologues
    def exact_world?(ids)
      return super unless BlueWindowsPocoKanto.admitted?(ids)
      super(ids.reject { |id,_| BlueWindowsPocoKanto::IDS.include?(id) })
    end
  end

  def self.install!
    return true if @bound
    return false unless admitted?(load_data("Data/MapInfos.rxdata"))
    types, teams, encounters = BLUE_WINDOWS_POCO_KANTO_CATALOG
    types.each do |kind,(name,gender)|
      key=("BLUE_KANTO_WEST_"+kind).to_sym
      raise "Kanto type already claimed: #{key}" if GameData::TrainerType.exists?(key)
      GameData::TrainerType.register(id:key,real_name:name,gender:gender,base_money:32,skill_level:35)
    end
    bound = {}
    teams.each do |kind,name,party,events|
      type=("BLUE_KANTO_WEST_"+kind).to_sym
      key=[type,name,0]
      raise "Kanto trainer already claimed: #{key.inspect}" if GameData::Trainer::DATA.key?(key)
      roster=party.map do |symbol,level|
        spec=symbol.to_sym
        raise "Unknown Kanto trainer species #{spec}" unless GameData::Species.exists?(spec)
        {species:spec,level:level}
      end
      GameData::Trainer.register(id:key,trainer_type:type,real_name:name,version:0,pokemon:roster)
      events.each { |mid,eid,linked| bound[[mid,eid]]=[type,name,linked] }
    end

    encounters.each do |text_map, methods|
      mid=Integer(text_map,10)
      raise "Unexpected Kanto encounters scope" unless [365,369,650].include?(mid)
      key=:"#{mid}_0"
      chances,picks={},{}
      methods.each do |kind,row|
        type=kind.to_sym
        raise "Unknown Kanto encounter method #{type}" unless GameData::EncounterType.exists?(type)
        chances[type]=row.fetch("chance")
        picks[type]=row.fetch("vals").map do |weight,s,low,high|
          spec=s.to_sym
          raise "Unknown Kanto wild species #{spec}" unless GameData::Species.exists?(spec)
          [weight,spec,low,high]
        end
      end
      # The phone fixes these three exact Kanto-owned encounter records and
      # nothing else. Existing regional/global records are never replaced.
      GameData::Encounter.register(id:key,map:mid,version:0,step_chances:chances,types:picks)
    end
    [[650,"Rota 12",true],[651,"Portaria da Rota 12",false],[652,"Casa do pescador da Rota 12",false]].each do |id,name,outdoor|
      raise "Kanto map metadata already claimed: #{id}" if GameData::MapMetadata.try_get(id)
      GameData::MapMetadata.register(id:id,real_name:name,outdoor_map:outdoor)
    end
    BlueKantoWestSouth.bind_event_teams(bound)
    proof=BlueMapIDRegionalPrologue.singleton_class
    proof.prepend(PreservePrologues) unless proof.ancestors.include?(PreservePrologues)
    @bound=true
  end
end

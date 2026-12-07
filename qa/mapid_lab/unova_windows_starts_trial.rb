# Hosted-only regression: direct-start routing on the actual compiled 992-map game.
# The harness supplies the title choice and a disposable profile, not a starter.
module BlueUnova992Starts
  Q = BlueMapIDComposedQA
  CASES = {
    "decades"=>[0,"DECADES","Decades",9001],
    "kanto"=>[1,"KANTO","Kanto",278],
    "johto"=>[2,"JOHTO","Johto",1002],
    "hoenn"=>[3,"HOENN","Hoenn",2004],
    "sinnoh"=>[4,"SINNOH","Sinnoh",3000],
    "unova"=>[5,"UNOVA","Unova",4000],
  }.freeze

  module MenuInput
    def pbMessage(line,choices=nil,*_args)
      BlueUnova992Starts.reply(line,choices)
    end
  end

  module DisposableName
    def pbCharacterSelect
      BlueUnova992Starts.profile_input
    end
  end

  def self.reply(line,choices)
    expected=CASES.values.map { |row| _INTL(row[2]) }
    Q.require!(choices.is_a?(Array) && choices.first(6)==expected,"wrong native title options: #{line} #{choices.inspect}")
    @title_choices+=1
    Q.require!(@title_choices==1,"title asked for a second choice")
    @selected
  end

  def self.profile_input
    @identity_calls+=1
    Q.require!(@identity_calls==1 && $player.party.empty?,"identity followed an unexpected starter grant")
    $player.name="MapID QA"
  end

  def self.run(key,saves)
    @selected,region,_label,map=CASES.fetch(key)
    modern=@selected>=2
    @title_choices=0
    @identity_calls=0
    Q.require!(Dir.empty?(saves),"direct start would use an existing save")
    Q.require!($data_system.start_map_id==9001,"Decades native start changed")
    initial=[map,$data_system.start_x,$data_system.start_y]
    point=modern ? BlueMapIDRegionalPrologue.verified_spawn(region) : nil
    if modern
      Q.require!(point.is_a?(Array) && point.size==4 && point[0]==map && point[3]==2,
                 "regional source point changed for #{region}: #{point.inspect}")
      initial=point.first(3)
    elsif region=="KANTO"
      initial=[278,25,7]
    end
    BlueKantoTitle.singleton_class.prepend(MenuInput)
    BlueMapIDLabRegionalStart.singleton_class.prepend(DisposableName)
    Q.require!(BlueKantoTitle.choose_start_region==(@selected.zero? ? :decades : :integrated),
               "native title refused #{region}")
    Game.start_new
    state=BlueRegions.snapshot
    Q.require!(Q.position==initial && state.values_at("initial","current")==[region,region] &&
      $player.party.empty? && $player.badge_count.zero? &&
      state.fetch("travel_history",[]).empty? && Dir.empty?(saves),
      "direct start drift #{region}: #{Q.position.inspect}, party=#{$player.party.length}")
    if modern
      Q.require!(@identity_calls==1 && $player.name=="MapID QA" &&
        BlueMapIDLabRegionalStart.prologue_pending?(region),"physical prologue not pending for #{region}")
    else
      Q.require!(@identity_calls==0,"legacy intro path changed")
    end
    if region=="DECADES"
      airport=load_data("Data/Map9032.rxdata").events.fetch(3)
      Q.require!(airport.pages.flat_map(&:list).any? { |row|
        row.code==201 && row.parameters==[0,9077,19,17,2,1]
      },"Decades airport route changed")
    end
    BlueUnova992Gift.run(saves) if region=="UNOVA"
    puts "UNOVA_WINDOWS_DIRECT_START_OK region=#{region} map=#{map} empty_party=1 writes=0"
  end
end

# Existing approved Klawf locations, Android QA only. No new map ID.
module PaldeaKlawfAndroidChamberQA
  MID=8014
  ASSET="Data/blue-paldea-integrated-qa/KlawfChamberDonor8014.rxdata".freeze
  ASSET_PIN="3f48829130956fa504abac082c1b8d3be0f8dd7749680a9001d5786a709c9e05".freeze
  EXPECTED={2=>[33,14,"Paldea: Klawf at the southern cliffs [QA]"],
    3=>[42,17,"Paldea: Klawf and Arven at the den [QA]"],
    4=>[42,12,"Paldea: mouth of Klawf's den [QA]"],
    5=>[86,19,"Paldea: return from Klawf's den [QA]"],
    6=>[88,11,"Paldea: Arven shares the Sweet Herba Mystica [QA]"]}.freeze
  RECTS=[[2368,0,2880,512],[2880,0,3264,512],[2368,512,2880,704],[2880,512,3264,704],
         [3456,0,3968,512],[3968,0,4352,512],[3456,512,3968,736],[3968,512,4352,736]].map(&:freeze).freeze
  ART={
    "Graphics/Characters/PaldeaQAKlawfTitan.png"=>"734fc32d43a95940c9afbd49156ba7d5317b0d706ab46443cd046e5a635fa605",
    "Graphics/Pictures/PaldeaApproved8014/015.png"=>"0418bc9e568e3c3318cf37bc5be9f4de93faecf399238029e386f394f48e4414",
    "Graphics/Pictures/PaldeaApproved8014/016.png"=>"a56cf2c60aa140c2c53f2f16dcbec631eb9a76ffd486dd89a4415360793f20f9",
    "Graphics/Pictures/PaldeaApproved8014/017.png"=>"c01fb34e4b948c66ea318230777fea8215c7d57cae386f82e69338867810589c",
    "Graphics/Pictures/PaldeaApproved8014/018.png"=>"0183085f90450d5a9772f7f0be028e018396ffd01ee8ec3dea92718bee9e39b5",
    "Graphics/Pictures/PaldeaApproved8014/019.png"=>"1bcae37b571b7ff42e6ac9e61ab9c4b9f2fef3520fa71f0a806048090030937e",
    "Graphics/Pictures/PaldeaApproved8014/020.png"=>"4e16a111d05229bc18db751e2697890fbcffc6c64939775e8111159dbf64467c",
    "Graphics/Pictures/PaldeaApproved8014/021.png"=>"b1224fd079b9cd36cd357682d0c94fc7c1343a64e8bd7390647be6ccac1dafa0",
    "Graphics/Pictures/PaldeaApproved8014/022.png"=>"124e34203e462fe86ad2a1bae1d55da3e4c991140fab477d8f2c48a087c65fdd"
  }.freeze

  def self.load_donor!
    bytes=PaldeaAndroidDisposableProfile.verify!(ASSET,ASSET_PIN,BlueMapIDKalosStartSeal.crypto,1_000_000)
    m=Marshal.load(bytes)
    raise "Unexpected approved Klawf reference" unless m.is_a?(RPG::Map) && [m.width,m.height]==[136,48] &&
      EXPECTED.all? { |id,(x,y,name)| ev=m.events[id]; ev.is_a?(RPG::Event) && [ev.id,ev.x,ev.y,ev.name]==[id,x,y,name] }
    m
  end

  def self.merge(old, donor)
    raise "Klawf outdoor base drift" unless old.is_a?(RPG::Map) && [old.width,old.height]==[68,48] &&
      old.events.is_a?(Hash) && EXPECTED.keys.none? { |id| old.events.key?(id) }
    copy=Marshal.load(Marshal.dump(old))
    table=Table.new(136,48,3)
    (0...48).each do |y|
      (0...136).each do |x|
        3.times { |z| table[x,y,z]=x<68 ? old.data[x,y,z] : donor.data[x,y,z] }
      end
    end
    EXPECTED.each_key do |id|
      ev=donor.events.fetch(id)
      raise "Klawf event overlaps outdoor" if copy.events.values.any? { |old_ev| [old_ev.x,old_ev.y]==[ev.x,ev.y] }
      copy.events[id]=Marshal.load(Marshal.dump(ev))
    end
    copy.instance_variable_set(:@width,136)
    copy.instance_variable_set(:@data,table)
    copy
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && BluePocoPaldeaNative.active?(MID) &&
      BluePocoPaldeaNative.dimensions(MID)==[68,48]
    plan=BLUE_PALDEA_RASTER_PLAN.fetch(MID)
    return false unless plan[0,2]==[68,48] && plan[2].length==15
    ART.each { |path,pin| PaldeaAndroidDisposableProfile.verify!(path,pin,BlueMapIDKalosStartSeal.crypto,4_000_000) }
    load_donor!
    plan.replace([136,48,plan[2]+RECTS])
    BluePocoPaldeaNative.singleton_class.prepend(Override)
    true
  end

  module Override
    def dimensions(id)
      id==MID ? [136,48] : super
    end
    def read_owned_map(id,&block)
      base=super
      return base unless id==MID
      donor=PaldeaKlawfAndroidChamberQA.load_donor!
      PaldeaKlawfAndroidChamberQA.merge(base,donor)
    end
  end
end

# The same Titan is shown at only one of its two authored positions.
module PaldeaKlawfOutdoors
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  STANDS={cliff:[33,15].freeze,chase:[41,17].freeze}.freeze

  def self.active?(global,phase)
    K::H.briefed?(global) && K.stage(global)==K::PHASES[phase]
  end

  def self.update_map(map)
    return unless map && map.map_id==K::MAP && $PokemonGlobal
    map.events.each_value do |event|
      phase=K::LABELS.key(event.name)
      next unless STANDS.key?(phase)
      visible=active?($PokemonGlobal,phase)
      event.transparent=!visible
      event.through=!visible
    end
  end

  def self.on_event(id,event,phase)
    return unless STANDS.key?(phase) && $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,K::LABELS[phase]) &&
                  [$game_player.x,$game_player.y]==STANDS[phase] &&
                  active?($PokemonGlobal,phase)
    if phase==:cliff
      pbMessage("O Klawf Titã desce da encosta e bloqueia o caminho!")
    else
      pbMessage("Arven: Ele ficou mais forte! Meu Shellder vai lutar ao seu lado.")
    end
    result=K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:phase,battle:N.method(:battle),
         feed:->(*) { false },reset:-> { $player.heal_party },edition:N.edition($PokemonGlobal))
    case result
    when :unfinished
      pbMessage("Arven: Confira se sua equipe pode lutar e tente novamente.")
    when :pursuit
      pbMessage("Klawf escapou em direção à entrada rochosa.")
    when :herba_room
      pbMessage("Arven: Vencemos! Vamos ver o que o Klawf encontrou na caverna.")
    when :lost_retry
      pbMessage("Arven: Recupere o fôlego. Podemos tentar de novo.")
    end
    update_map($game_map)
  end

  module Refresh
    def initialize(*args,&blk)
      PaldeaKlawfOutdoors.update_map(args[0]) if args[0].respond_to?(:events)
      super
      PaldeaKlawfOutdoors.update_map(@map) if defined?(@map)
    end
  end
end

Spriteset_Map.prepend(PaldeaKlawfOutdoors::Refresh) if defined?(Spriteset_Map) && !Spriteset_Map.ancestors.include?(PaldeaKlawfOutdoors::Refresh)

# The sole approved Sweet Herba Mystica chamber opens after both owned Klawf fights.
module PaldeaKlawfDen
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  OWNER={enter:"Paldea: mouth of Klawf's den [QA]",leave:"Paldea: return from Klawf's den [QA]"}.freeze

  def self.guard?(id,event,side,x,y)
    return false unless OWNER.key?(side) &&
      $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,OWNER.fetch(side)) &&
      [$game_player.x,$game_player.y]==[x,y]
    side==:leave || K.herba_access?($PokemonGlobal)
  end

  def self.share?(dragon,item)
    return false unless item==:SWEET_HERBA_MYSTICA && [:KORAIDON,:MIRAIDON].include?(dragon)
    name=dragon==:KORAIDON ? "Koraidon" : "Miraidon"
    if pbMessage("Arven preparou um sanduíche com a Herba Mystica Doce. Quer compartilhar com #{name}?",
                 ["Compartilhar","Agora não"],2)==0
      pbMessage("Arven: Você achou a primeira Herba Mystica. É só o começo da nossa busca!")
      pbMessage("#{name} comeu o sanduíche e recuperou parte da força.")
      true
    else
      false
    end
  end

  def self.meal(id,event,x,y)
    return unless [$game_player.x,$game_player.y]==[x,y]
    K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step: :meal,
              battle:->(*) { false },feed:method(:share?),reset:-> {},edition:N.edition($PokemonGlobal))
  end
end


raise "Klawf adapter unavailable" unless PaldeaKlawfAndroidChamberQA.bind!

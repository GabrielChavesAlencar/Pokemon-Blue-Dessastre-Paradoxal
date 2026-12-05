# Draft only; no bootstrap starts or arms this module.
module PaldeaA03nPhysicalIntro
  BRANCH="refs/heads/qa/mapid-paldea-a03p-first-mom-native-draft"
  ROWS={
    451=>[8027,22,8,22,9,8,"FRLG_Pilot_NPC 28",0].freeze,
    452=>[8027,22,16,22,17,8,"NPC_FRLG_Gentleman",0].freeze,
    453=>[8027,9,5,9,6,8,"",526].freeze,
    454=>[8000,12,12,13,12,4,"NPC_FRLG_Gentleman",0].freeze,
    455=>[8000,14,12,13,12,6,"FRLG_Pilot_NPC 28",0].freeze,
    456=>[8000,26,18,27,18,4,"NPC_FRLG_Gentleman",0].freeze
  }.freeze
  LINES={
    451=>"Mãe: Bom dia! Você chegou bem na hora. Ouvi alguém na porta.",
    452=>"Clavell: Vim em nome da Academia. Pegue seu chapéu e sua mochila no quarto; depois nos encontramos lá fora.",
    453=>"Seu chapéu e sua mochila estão junto à mesa.",
    454=>"Clavell: Conheça os três Pokémon que vieram comigo. Vamos conversar de novo perto da casa da Nemona.",
    455=>"Mãe: Leve o telefone com você quando for conhecer seus novos companheiros.",
    456=>"Clavell: É aqui, em frente à casa da Nemona, que você vai escolher seu primeiro parceiro."
  }.freeze

  class Order
    IDS=[451,452,453,454,455,456].freeze
    attr_reader :index
    def initialize
      @index=0
    end
    def next_id
      IDS[@index]
    end
    def accept(id, observed)
      row=PaldeaA03nPhysicalIntro::ROWS[id]
      return false unless id==next_id && row && observed==[row[0],row[3],row[4],row[5]]
      yield
      @index+=1
      true
    end
  end

  def self.start(profile,nonce)
    profile=File.realpath(profile)
    saves=File.realpath(File.join(profile,"saves"))
    return false unless ENV["GITHUB_ACTIONS"]=="true" && ENV["RUNNER_ENVIRONMENT"]=="github-hosted" &&
      ENV["GITHUB_REPOSITORY"]=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
      PaldeaA03lHomeNative.intro_ids.include?(451) && ENV["BLUE_PALDEA_HOME_PROLOGUE_QA"]=="1" &&
      File.basename(profile).casecmp?("blue-paldea-prologue-action-profile") &&
      File.dirname(saves).casecmp?(profile) && File.realpath(SaveData::SAVE_DIR).casecmp?(saves) &&
      Dir.empty?(saves) && nonce.match?(/\A[0-9a-f]{24}\z/) && !@order && $scene.is_a?(Scene_Map) &&
      [$game_map.map_id,$game_player.x,$game_player.y]==[8027,9,6] && $player.party.empty?
    @watch=[$player.object_id,saves].freeze
    @order=Order.new
    true
  end

  def self.activate_one(id)
    return false unless PaldeaA03lHomeNative.intro_ids.include?(id) &&
      @order && @watch && @order.next_id==id && !@operation && !@poisoned &&
      defined?(PaldeaA03oSingleAction) && $player.object_id==@watch[0] && Dir.empty?(@watch[1])
    @operation=PaldeaA03oSingleAction::Transaction.new(@order,id,PaldeaA03oSingleAction::NativeAction.new(id,@watch))
    begin
      @operation.drive
    ensure
      @poisoned=true if @operation.unsafe?
      @operation=nil
    end
  end

  def self.contact(id)
    row=ROWS[id]
    return false unless row && PaldeaA03lHomeNative.intro_ids.include?(id) && @order && @watch && @order.next_id==id &&
      $player.object_id==@watch[0] && $player.party.empty? && Dir.empty?(@watch[1]) &&
      !$DEBUG && !$game_player.through && !$game_temp.player_transferring && !$game_temp.in_battle
    mid,ax,ay,px,py,dir,graphic,tile=row
    e=$game_map.events[id]
    interp=pbMapInterpreter
    return false unless e && interp.running? && interp.get_self.equal?(e) &&
      interp.instance_variable_get(:@event_id)==id && [e.x,e.y,e.trigger]==[ax,ay,0] &&
      e.character_name.to_s==graphic && e.tile_id==tile && $game_self_switches[[mid,id,"C"]] &&
      e.list.map { |c| [c.code,c.indent,c.parameters] }==[[355,0,["PaldeaA03nPhysicalIntro.contact(#{id})"]],[0,0,[]]]
    seen = [$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]
    return false unless @operation
    @operation.observe(id,seen) { pbMessage(LINES.fetch(id)) }
  end
end

# Coordinated Route 2 callbacks for an isolated, explicitly signed world.
# Requiring this module never starts the chapter or changes an installation.
module BlueGalarRoute2Session
  IDS={leon_tutorial:7290,magnolia_chat:7291,hop_outdoors:7292,star:7293,band:7294}.freeze
  def self.prepare(revision:,contacts:,opening_chapter:,isolated:,attest:)
    return nil unless revision.is_a?(String)&&revision.match?(/\A[a-f0-9]{64}\z/)&&
      contacts.is_a?(Hash)&&contacts.keys.sort==IDS.keys.sort&&
      [opening_chapter,isolated,attest].all?{|p|p.is_a?(Proc)}&&isolated.call==true
    story=BlueGalarRoute2Story
    hop=BlueGalarRoute2HopCheckpoint
    after=BlueGalarRoute2AfterBattle
    return nil unless story::REVISION_PINS.key?(revision)&&hop::PINS.key?(revision)&&after::PINS.key?(revision)&&
      !story.active&&!hop.active&&!after.active
    rows={}
    contacts.each do |key,row|
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:id,:map,:xy,:approach,:direction,:sha256].sort&&
        row[:id]==IDS.fetch(key)&&row[:map]==story::SCENE.fetch(key).first&&
        [row[:xy],row[:approach]].all?{|q|q.is_a?(Array)&&q.length==2&&q.all?{|n|n.is_a?(Integer)&&n>=0}}&&
        [2,4,6,8].include?(row[:direction])&&row[:sha256].is_a?(String)&&row[:sha256].match?(/\A[a-f0-9]{64}\z/)
      rows[key]=row.merge(xy:row[:xy].dup.freeze,approach:row[:approach].dup.freeze,
        sha256:row[:sha256].dup.freeze).freeze
    end
    Session.new(revision,rows.freeze,opening_chapter,isolated,attest)
  rescue StandardError
    nil
  end

  class Session
    def initialize(revision,rows,opening,isolated,attest)
      @revision,@rows,@opening,@isolated,@attest=revision,rows,opening,isolated,attest
    end
    def mount!
      return false unless !@attempted&&@isolated.call==true&&
        !BlueGalarRoute2Story.active&&!BlueGalarRoute2HopCheckpoint.active&&!BlueGalarRoute2AfterBattle.active
      @attempted=true
      callback=method(:authenticate).to_proc
      hop=BlueGalarRoute2HopCheckpoint.configure!(revision:@revision,authenticate:callback)
      aftermath=BlueGalarRoute2AfterBattle.configure!(revision:@revision,authenticate:callback,
        chapter_stage:-> {@contract.stage if @enabled})
      @contract=BlueGalarRoute2Story.configure!(revision:@revision,
        contacts:@rows.transform_values{|r|r.reject{|k,_|k==:map}},
        attest_map:->(m,id,pin){@enabled&&@isolated.call==true&&@attest.call(m,id,pin)==true},
        read_opening:method(:opening_receipt).to_proc,
        read_tutorial:method(:tutorial).to_proc,
        read_hop:hop.method(:outcome).to_proc,
        read_award:->(key,o,i){key==:magnolia_chat ? heal(o,i) : aftermath.receive(key,o,i)})
      @contract.singleton_class.prepend(RewardAtTutorialContact)
      @enabled=true
    rescue StandardError
      @enabled=false
      false
    end

    def starter_receipt(meta)
      return nil unless @enabled&&@isolated.call==true&&meta&&meta.equal?($PokemonGlobal)&&$player
      row=BlueGalarApprovedOpening.starter_receipt
      return nil unless row.is_a?(Hash)&&row[:owner_id]==$player.id&&row[:personal_id].is_a?(Integer)&&
        BlueGalarRoute2Story::PROTAGONIST.include?(row[:species])
      row
    end

    def band_receipt(meta)
      owner=starter_receipt(meta)
      row=owner && @contract.band_receipt(meta)
      return nil unless row&&row[:owner_id]==owner[:owner_id]&&row[:starter_personal_id]==owner[:personal_id]&&
        $bag&&$bag.quantity(:BLUE_GALAR_DYNAMAXBAND)==1
      row
    end

    def wild_ready?(meta)
      opening_receipt(meta)&&[:tutorial_finished,:magnolia_healed,:endorsed,:star_granted,:band_ready].include?(@contract.stage)
    end

    private
    def opening_receipt(meta)
      row=starter_receipt(meta)
      chapter=@opening.call
      row && chapter&&chapter.respond_to?(:route2_ready?)&&chapter.route2_ready? == true&&
        {owner_id:row[:owner_id],starter_personal_id:row[:personal_id],starter:row[:species],center_complete:true}.freeze
    end
    def authenticate(map,i,owner)
      return false unless @enabled&&@isolated.call==true&&owner.is_a?(Array)&&owner.size==5&&
        owner[0].equal?($player)&&owner[1].equal?($PokemonGlobal)&&$player&&owner[2]==$player.id&&
        map&&map.equal?($game_map)&&$game_player&&$game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?
      row=opening_receipt(owner[1])
      return false unless row&&row[:starter_personal_id]==owner[3]&&row[:starter]==owner[4]
      e=i.get_self
      return false unless e
      name=IDS.key(e.id)
      d=name && @rows[name]
      d&&d[:map]==map.map_id&&e.map_id==map.map_id&&map.events[e.id].equal?(e)&&
        e.name==BlueGalarRoute2Story::SCENE.fetch(name)[1]&&e.trigger==0&&e.list.equal?(i.instance_variable_get(:@list))&&
        [e.x,e.y]==d[:xy]&&[$game_player.x,$game_player.y,$game_player.direction]==[*d[:approach],d[:direction]]&&
        @attest.call(map,d[:map],d[:sha256])==true
    end
    def tutorial(owner,i)
      return nil unless authenticate($game_map,i,owner)&&$bag&&!$player.party.empty?
      box=$bag; roster=$player.party.map{|m|[m.personalID,m.species]}
      count=box.quantity(:POKEBALL)
      pbMessage("Leon: Enfraqueça o Pokémon selvagem sem deixá-lo desmaiar.".dup)
      pbMessage("Leon: Abra a Bolsa e jogue uma Poké Bola. Se escapar, tente de novo.".dup)
      choice=pbMessage("Leon: Pronto para tentar?".dup,["Entendi".dup,"Depois".dup],-1)
      return nil unless choice==0&&authenticate($game_map,i,owner)&&$bag.equal?(box)&&
        box.quantity(:POKEBALL)==count&&roster==$player.party.map{|m|[m.personalID,m.species]}
      {action: :leon_tutorial,owner:owner[2],starter_id:owner[3],outcome: :native_tutorial}.freeze
    end
    def heal(owner,i)
      return nil unless authenticate($game_map,i,owner)
      roster=$player.party.dup
      pbMessage("Magnolia: Antes da batalha, vou cuidar da equipe de vocês.".dup)
      return nil unless authenticate($game_map,i,owner)&&!roster.empty?&&roster.size==$player.party.size&&
        roster.each_with_index.all?{|m,j|m.equal?($player.party[j])}
      roster.each(&:heal)
      return nil unless roster.all?{|m|m.hp==m.totalhp&&m.status==:NONE}
      {action: :magnolia_chat,owner:owner[2],starter_id:owner[3],outcome: :native_conversation_healed}.freeze
    end
  end
  private_constant :Session

  module RewardAtTutorialContact
    def progress!(key,interpreter)
      status=super
      if key==:leon_tutorial&&[:progressed,:already_done].include?(status)
        value=claim_leon_balls!(interpreter)
        pbMessage("Leon entregou 20 Poké Bolas!".dup) if value==:granted
      end
      status
    end
  end
end

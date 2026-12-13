# Hosted-only activation of the first two actual Route 2 Action pages.
# Text-based capture lesson for this 2D adaptation. It does not stage a
# fake capture, add a Pokémon, or claim an animated Switch tutorial.
module BlueGalarG02NativeStory
  IDS={leon_tutorial:7290,magnolia_chat:7291,hop_outdoors:7292,star:7293,band:7294}.freeze
  LIVE=[:leon_tutorial,:magnolia_chat].freeze
  def self.descriptor(profile)
    text=BlueGalarG02NativeSonia.blob(File.join(profile,"g02-story-caps.tsv"),
                                   ENV.fetch("BLUE_GALAR_G02_STORY_MANIFEST"))
    rows=text.lines.map do |line|
      a=line.strip.split("\t")
      raise "Galar invalid sealed story row" unless a.size==9 &&
        a[1,7].all?{|v|v.match?(/\A\d{1,4}\z/)} && a[8].match?(/\A[0-9a-f]{64}\z/)
      k=a[0].to_sym
      id,mid,x,y,px,py,face=a[1,7].map(&:to_i)
      raise "Galar unknown sealed story role" unless IDS.fetch(k)==id &&
        BlueGalarRoute2Story::SCENE.fetch(k).first==mid
      [k,{id:id,map:mid,xy:[x,y],approach:[px,py],direction:face,sha256:a.last}]
    end
    raise "Galar incomplete native story roles" unless rows.map(&:first).uniq.sort==IDS.keys.sort
    @plan=rows.to_h
  end
  def self.asset(role)
    case role
    when :leon_tutorial,:star then BlueGalarG01R::LEON
    when :hop_outdoors then "trainer_BLUE_GALAR_HOP_QA"
    else "trainer_BLUE_GALAR_MAGNOLIA_QA"
    end
  end
  def self.binding
    @plan
  end
  def self.open(c,profile)
    raise "Galar outside story proof profile" unless ENV.fetch("GITHUB_ACTIONS")=="true" &&
      ENV.fetch("BLUE_GALAR_L_MODE")=="weald_continue" && BlueGalarG01W.writes.empty? &&
      $player.save_slot=="File A" && @plan && !@chapter
    # Only the exact approved pages certified by the already attested
    # six-map controller can enter the story contract.
    @chapter=BlueGalarRoute2Story.configure!(revision:ENV.fetch("BLUE_GALAR_G02_STORY_REVISION"),
      contacts:@plan.transform_values{|r|r.reject{|k,_|k==:map}},
      attest_map:proc{|native,mid,digest|
        role=mid==7012 ? :r02 : :magnolia
        BlueGalarG02NativeSonia.attest(native,role,digest)
      },
      read_opening:proc do |meta|
        b=BlueGalarApprovedOpening.starter_receipt
        b && meta.equal?($PokemonGlobal) && c.route2_ready? &&
          {owner_id:b[:owner_id],starter_personal_id:b[:personal_id],starter:b[:species],center_complete:true}
      end,
      read_tutorial:method(:tutorial).to_proc,
      read_hop:proc{|*|nil},read_award:method(:response).to_proc)
  end
  def self.stage
    @chapter.stage
  end
  def self.tutorial(owner,interpreter)
    before=$player.party.map{|m|[m.personalID,m.species]}
    count=$bag.quantity(:POKEBALL)
    pbMessage("Leon: Enfraqueça o Pokémon selvagem, mas não deixe ele desmaiar.".dup)
    pbMessage("Leon: Abra a Bolsa e jogue uma Poké Bola. Se escapar, tente de novo.".dup)
    choice=pbMessage("Leon: Pronto para tentar?".dup,["Entendi".dup,"Depois".dup],-1)
    return nil unless choice==0 && owner[0].equal?($player) &&
      $player.party.map{|m|[m.personalID,m.species]}==before && count==$bag.quantity(:POKEBALL)
    {owner:owner[2],starter_id:owner[3],action: :leon_tutorial,outcome: :native_tutorial}.freeze
  end
  def self.response(key,owner,interpreter)
    return nil unless key==:magnolia_chat
    party=$player.party.dup
    pbMessage("Magnolia: Leon, deixe os dois mostrarem o que sabem numa batalha.".dup)
    pbMessage("Magnolia: Antes disso, vou cuidar da equipe de vocês.".dup)
    return nil unless owner[0].equal?($player) && owner[1].equal?($PokemonGlobal) &&
      party.length>0 && party.each_with_index.all?{|m,i|m.equal?($player.party[i])} &&
      party.length==$player.party.length
    party.each(&:heal)
    return nil unless party.all?{|m|m.hp==m.totalhp && m.status==:NONE}
    {owner:owner[2],starter_id:owner[3],action:key,outcome: :native_conversation_healed}.freeze
  end
  def self.action!(key,interpreter)
    return unless @chapter && LIVE.include?(key)
    step=@chapter.progress!(key,interpreter)
    if key==:leon_tutorial && [:progressed,:already_done].include?(step)
      grant=@chapter.claim_leon_balls!(interpreter)
      pbMessage("Leon entregou 20 Poké Bolas!".dup) if grant==:granted
    end
    step
  end
end

module BlueGalarG01LWindows
  def self.g02_story_face(key,press_key=nil)
    b=BlueGalarG02NativeStory.binding.fetch(key)
    g02_walk(*b[:approach])
    q=BlueGalarG02Choice
    q.key=press_key
    q.used=false
    q.since=System.uptime
    g02_native_action(b[:id],[b[:map],*b[:approach]],b[:direction],[b[:map],*b[:approach]])
    need(q.used,"story lesson choice was not selected in native menu") if press_key
  ensure
    q.key=nil if q
  end
  def self.g02_story_leon
    ch=BlueGalarG02NativeStory
    balls=$bag.quantity(:POKEBALL)
    need(ch.stage==:before_tutorial,"early Route 2 story already progressed")
    g02_story_face(:leon_tutorial,Input::BACK)
    need(ch.stage==:before_tutorial && $bag.quantity(:POKEBALL)==balls,"cancelled lesson advanced or gave the gift")
    g02_story_face(:leon_tutorial,Input::USE)
    need(ch.stage==:tutorial_finished && $bag.quantity(:POKEBALL)==balls+20,
         "authentic lesson or exact independent twenty-ball award missing")
    g02_story_face(:leon_tutorial)
    need(ch.stage==:tutorial_finished && $bag.quantity(:POKEBALL)==balls+20,"Leon duplicated reward")
    BlueGalarG01W.progress("g02-native-Leon-cancel-no-award-explicit-choice-exactly-20-once")
  end
  def self.g02_story_magnolia
    ch=BlueGalarG02NativeStory
    roster=$player.party.dup
    # Only this unsaved QA file simulates missing HP to test the authentic
    # stock heal effect. Do not infer a heal from an already-full team.
    need(roster.first.totalhp>1 && BlueGalarG01W.writes.empty?,"unsuitable disposable wounded party")
    roster.first.hp=roster.first.totalhp-1
    g02_story_face(:magnolia_chat)
    need(ch.stage==:magnolia_healed && roster.each_with_index.all?{|m,i|m.equal?($player.party[i]) && m.hp==m.totalhp},
         "native Magnolia talk did not heal same owner and advance once")
    g02_story_face(:magnolia_chat)
    need(ch.stage==:magnolia_healed && BlueGalarG01W.writes.empty?,"second heal/prerequisite altered saved state")
    @g02_story_prefix_native=true
    BlueGalarG01W.progress("g02-native-Magnolia-talk-and-same-party-stock-heal")
    # Return to the sealed exit approach after the actual conversation.
    g02_walk(11,16)
  end
end

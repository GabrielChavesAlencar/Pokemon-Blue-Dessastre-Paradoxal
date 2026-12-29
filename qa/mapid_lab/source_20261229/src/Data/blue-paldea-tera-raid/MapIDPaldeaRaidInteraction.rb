# Explicit native UI controller; loading never installs.
module MapIDPaldeaRaidInteraction
  class Controller
    attr_reader :last_error
    def initialize(catalog:,mapping:)
      @catalog,@mapping=catalog,mapping
      @coordinator=@bridge=@selection=@pending=nil
      @busy=false
    end
    def tr(pt,en); MapIDRaidPokemonSelector.tr(pt,en); end
    def msg(pt,en=nil); pbMessage(en ? tr(pt,en) : pt); end
    def choose(pt,en,labels); BlueBattleLab.choose(tr(pt,en),labels,0); end
    def bind!(coordinator,bridge,authorized:false)
      return false unless authorized.equal?(true)&&!@busy&&!@pending&&
        coordinator.is_a?(MapIDPaldeaRaidWorld::Coordinator)&&coordinator.ready?&&
        bridge.respond_to?(:run)&&bridge.authorized?&&MapIDRaidPokemonSelector.ready?
      @coordinator,@bridge=coordinator,bridge
      true
    end
    def host_selector
      ->(player) do
        row=@selection
        @selection=nil
        next nil unless player.equal?($player)&&row
        case row[:origin]
        when :party
          next nil unless player.party[row[:party_index]].equal?(row[:pokemon])
        when :box
          next nil unless $PokemonStorage&&$PokemonStorage[row[:box],row[:slot]].equal?(row[:pokemon])
        else
          next nil
        end
        row
      end
    end
    def eligible_balls
      rows=[]
      return rows unless $bag
      GameData::Item.each do |item|
        next unless item.is_poke_ball?
        qty=$bag.quantity(item.id)
        rows << [item.id,item.name,qty] if qty>0
      end
      rows.sort_by{|r|[r[1],r[0].to_s]}
    end
    def choose_ball
      loop do
        balls=eligible_balls
        if balls.empty?
          n=choose("Sem Poké Bolas na bolsa.","No Poké Balls in the Bag.",
            [tr("Receber itens sem capturar","Get rewards without catching"),tr("Decidir depois","Decide later")])
          return n==0 ? [:skip,nil] : [:later,nil]
        end
        n=choose("Capturar o Pokémon derrotado?","Catch the defeated Pokémon?",
          [tr("Capturar","Catch"),tr("Não capturar","Don't catch"),tr("Decidir depois","Decide later")])
        return [:later,nil] unless n==0||n==1
        if n==1
          yn=choose("Confirmar que não deseja capturar?","Confirm skipping the catch?",
            [tr("Sim, receber somente itens","Yes, rewards only"),tr("Voltar","Back")])
          return [:skip,nil] if yn==0
          next
        end
        i=choose("Escolha uma Poké Bola","Choose a Poké Ball",balls.map{|r|"#{r[1]} x#{r[2]}"}+[tr("Voltar","Back")])
        next unless i.is_a?(Integer)&&i>=0&&i<balls.length
        ball=balls[i][0]
        return [:catch,ball] if $bag.quantity(ball)>0
      end
    end
    def preview(den)
      typ=BluePaldeaTeraRaid::Catalog::TERA_TYPES.fetch(den.fetch("tera_type_id"))
      name=GameData::Type.get(typ.to_sym).name
      title=tr("Teraincursão","Tera Raid")+" | #{name} | #{den.fetch('star')} "+tr("estrelas","stars")
      title+=" | "+tr("Cristal negro","Black crystal") if den["black"]==true
      viewport=sprite=nil
      begin
        profile=@catalog.profile(den.fetch("encounter_id"))
        mapped=@mapping.profile(profile,tera_id:den.fetch("tera_type_id"))
        raw=mapped.fetch(:species)
        species,form=raw.is_a?(Array) ? raw : [raw,0]
        viewport=Viewport.new(0,0,Graphics.width,Graphics.height)
        viewport.z=99980
        sprite=PokemonSprite.new(viewport)
        sprite.visible=false
        sprite.setSpeciesBitmap(species,0,form,false,false,false)
        if sprite.bitmap&&sprite.bitmap.width>0&&sprite.bitmap.height>0
          sprite.color=Color.new(0,0,0,255)
          sprite.ox=sprite.bitmap.width/2;sprite.oy=sprite.bitmap.height/2
          ratio=[Graphics.width*0.45/sprite.bitmap.width,Graphics.height*0.38/sprite.bitmap.height,1.5].min
          sprite.zoom_x=ratio;sprite.zoom_y=ratio
          sprite.x=Graphics.width/2;sprite.y=Graphics.height/3
          sprite.visible=true
        end
      rescue StandardError=>e
        @last_error="Raid silhouette: #{e.class}"
        sprite.visible=false if sprite
      end
      begin
        choose(title,title,[tr("Desafiar sozinho","Challenge alone"),tr("Sair","Leave")])==0
      ensure
        sprite.dispose if sprite&&!sprite.disposed?
        viewport.dispose if viewport&&!viewport.disposed?
      end
    end
    def same_save?(p)
      p[:world].equal?($PokemonGlobal)&&p[:player].equal?($player)&&p[:bag].equal?($bag)&&p[:storage].equal?($PokemonStorage)
    end
    def retry_notice
      msg("O resultado está pendente. Conclua neste mesmo cristal antes de sair do mapa ou fechar o jogo. Não será preciso repetir a batalha.","The result is pending. Finish at this same crystal before leaving the map or closing the game. Do not replay the battle.")
    end
    def show_receipt(receipt,ball)
      msg("Teraincursão concluída!","Tera Raid cleared!")
      msg("Pokémon capturado!","Pokémon caught!") if ball
      totals={}
      @mapping.ledger(receipt.fetch("ledger")).each do |r|
        id=r.fetch("native_item")
        totals[id]=(totals[id]||0)+r.fetch("quantity")
      end
      totals.map{|id,qty|"#{GameData::Item.get(id).name} x#{qty}"}.each_slice(3) do |items|
        msg(tr("Recompensas: ","Rewards: ")+items.join("\n"))
      end
    end
    def finish
      p=@pending
      return :locked unless p&&same_save?(p)
      ball=nil
      if p[:result].outcome==:victory
        decision,ball=choose_ball
        return :pending if decision==:later
      end
      begin
        status,receipt=@coordinator.resolve(p[:token],p[:result],ball:ball)
      rescue StandardError=>e
        @last_error="#{e.class}: #{e.message}"
        retry_notice
        return :pending
      end
      case status
      when :cleared
        @pending=nil
        begin
          show_receipt(receipt,ball)
        rescue StandardError=>e
          @last_error="Reward presentation: #{e.class}"
          msg("Recompensas entregues à sua bolsa.","Rewards delivered to your Bag.")
        end
      when :lost
        @pending=nil
        msg("A Teraincursão terminou sem vitória. Nenhum item de batalha foi recebido.","The Tera Raid ended without victory. No battle rewards received.")
      else
        retry_notice
        return :pending
      end
      status
    end
    # Existing binder calls this only from its owned native event.
    def call(coordinator,den_id,event_id,event)
      return :locked if @busy||!coordinator.equal?(@coordinator)||!@bridge||!coordinator.ready?
      @busy=true
      begin
        if @pending
          return :locked unless same_save?(@pending)
          unless @pending[:den]["id"]==den_id&&@pending[:event_id]==event_id&&
            @pending[:event].equal?(event)&&coordinator.owner?(@pending[:den],event_id,event)
            retry_notice
            return :pending
          end
          return finish
        end
        pair=coordinator.owned_snapshot(den_id,event_id,event)
        return :locked unless pair
        den=pair[1]
        status,lp=coordinator.claim_access(den_id,event_id,event)
        return status unless [:claimed,:already_claimed].include?(status)
        msg("#{lp.fetch('lp')} LP "+tr("recebidos!","received!")) if status==:claimed
        return :cancelled unless preview(den)
        @selection=@bridge.with_isolated_dex($player){MapIDRaidPokemonSelector.select}
        return :cancelled unless @selection
        session=coordinator.begin_raid(den_id,event_id,event)
        return :locked unless session
        token,handle=session.values_at(:token,:handle)
        begin
          result=@bridge.run(handle,token)
        rescue StandardError=>e
          @last_error="Native scene: #{e.class}: #{e.message}"
          coordinator.abandon(token)
          msg("A batalha não pôde ser concluída. Nenhuma recompensa de batalha foi concedida.","The battle could not finish. No battle rewards were granted.")
          return :failed
        end
        @pending={token:token,result:result,den:den,event_id:event_id,event:event,
          world:$PokemonGlobal,player:$player,bag:$bag,storage:$PokemonStorage}.freeze
        finish
      rescue StandardError=>e
        @last_error="#{e.class}: #{e.message}"
        if @pending
          retry_notice
          return :pending
        end
        msg("Não foi possível iniciar a Teraincursão.","Unable to start the Tera Raid.")
        :failed
      ensure
        @selection=nil
        @busy=false
      end
    end
    def pending?; !@pending.nil?; end
  end
end

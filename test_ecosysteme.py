import numpy as np
from math import *
import matplotlib.pyplot as plt
import random as rd

#simulation d'un ecosysteme minimaliste utilise pour convertir des infos sensorielles en infos motrices, en utilisant comme intermediaires des elements nutritifs
#ici on introduit trois elements nutritifs differents, parce que les infos sensorielles sont des vecteurs a quatre composantes

global eps
#petit nombre
eps = 1e-5

#capacites speciales : chaque case de self.profil contient le nb de points de competence (ou degre de maitrise/developpement) de l'individu dans la capacite ou fonction associee
#liste correspondances : le chiffre est l'indice dans self.profil
#0 | gene d'entree | l'individu est capable de convertir les infos sensorielles en elements nutritifs (plus le degre de maitrise associe est eleve plus il a de chances de se nourrir de cette facon)
#1 | gene de sortie | l'individu est capable de generer des infos motrices (plus le degre de maitrise associe est eleve plus il stimule fortement les output, qui generent les infos motrices)
#2 | gene de conversion AB | convertit une certaine proportion de la quantite d'element A en element B
#3 | gene de conversion AC | convertit une certaine proportion de la quantite d'element A en element C
#4 | gene de conversion BA | convertit une certaine proportion de la quantite d'element B en element A
#5 | gene de conversion BC | convertit une certaine proportion de la quantite d'element B en element C
#6 | gene de conversion CA | convertit une certaine proportion de la quantite d'element C en element A
#7 | gene de conversion CB | convertit une certaine proportion de la quantite d'element C en element B
#8 | capacite stockage A | determine la quantite maximale d'element A que l'individu peut stocker dans sa panse
#9 | capacite stockage B | determine la quantite maximale d'element B que l'individu peut stocker dans sa panse
#10| capacite stockage C | determine la quantite maximale d'element C que l'individu peut stocker dans sa panse
#11| reproduction | determine le nombre de tours minimum que doit attendre l'indiv avant de pouvoir se reproduire
#12| taille | la taille de l'individu determine la quantite totale d'elements nutritifs qu'il doit ingerer a chaque tour sous peine de mort. Cette quantite est retiree au contenu de sa panse.
#la taille determine aussi le nb de cases qu'il occupe physiquement (taille x taille), son allonge et sa vulnerabilite face aux carnivores
#13| preference | determine la proportion en chaque element nutritif a ingerer a chaque tour sous peine de mort
#14| carnivore  | permet de manger les indiv dont le degre de maitrise associe a la capacite est moins eleve
#15| necrophage | permet de se nourrir de la nourriture presente sur carte_bouffe (plus le degre de maitrise associe est eleve, plus l'indiv a de chances de se nourrir de cette façon)
#16| mobile		| permet de se deplacer d'un nb de cases egal au degre de maitrise associe

global tableau_pref
#liste donnant la correspondance entre la valeur de indiv.profil[13] et la composition en pourcentages (indiv.pref) du repas que l'indiv doit prendre chaque tour (cf formule ligne suivante)
#indiv.pref = tableau_pref[indiv.profil[13]]
#indiv.profil[13] est un entier allant de 0 a len(tableau_pref)-1
tableau_pref = [np.array([100,0,0]),np.array([0,100,0]),np.array([10,20,70]),np.array([20,70,10]),np.array([50,60,40]),np.array([40,50,60]),np.array([60,40,50])]

global nb_pref
nb_pref = len(tableau_pref)


#correspondances valeurs de info_senso et info sensorielles enregistrees :
#indice		type d'info sensorielle de info_senso[i]		interpretation des valeurs de info_senso[i]
#0			deplacement de l'indiv simule					1 -- deplacement vers la droite
#															2 -- deplacement vers le haut
#															3 -- deplacement vers la gauche
#															4 -- deplacement vers le bas
#															5 -- pas de deplacement
#1			presence ou non d'objet physique				1 -- presence d'un objet
#			a l'emplacement de l'individu simule			2 -- abscence d'objet

def find_indiv(population,num):
	#renvoie l'indice dans population de l'individu d'identifiant num
	g=0; d=len(population)-1; ind=(g+d)//2
	while d-g>1:
		if population[ind].identifiant<num:
			g=ind
		else:
			d=ind
		ind=(g+d)//2
	if population[g].identifiant==num:
		return g
	else:
		return d

def find_zone(pos,rayon,N):
	#renvoie les listes des abscisses et ordonnees a distance de rayon de la position pos pour un terrain de taille n
	i_min=pos[0]-rayon; i_max=pos[0]+rayon
	j_min=pos[1]-rayon; j_max=pos[1]+rayon
	I=list(range(i_min,i_max+1)); J=list(range(j_min,j_max+1))
	for k in range(len(I)):
		I[k]=I[k]%N
		J[k]=J[k]%N
	return I,J

def find_case(proba):
	#tire une case avec la distribution de proba donnee par proba array
	s=np.sum(proba)
	if s>0: #normalisation des probabilites si cela est possible
		proba=proba/s
		x=rd.random(); res=0; i=0
		while res<x:
			res+=proba[i]
			i+=1
		return i-1 #on renvoie l'indice de la case selectionnee
	else: #si normalisation impossible on prend une loi uniforme
		return floor(rd.random()*len(proba))

def stockage(vect,tot_repas):
	#renvoie la capacite stockage max associee au vecteur des deg de maitrise des genes 8 a 10 (len(liste)=3)
	return tot_repas*(3+vect)

def rendement(n):
	#renvoie le rendement d'un gene de conversion dont le degre de maitrise est n
	return 1-exp(-n/3)

'''
J = [0,1,3]
test = np.random.rand(4,4)
print("test = ",test)
print("J = ",J)
print("test[2,J] = ",test[2,J])
exit()
'''

def find_place(taille1,taille2,pos,Mental_Environment):
	#cherche a placer 2 carres de tailles taille1 et taille2 dans une zone centree sur pos
	#premiere etape : etendre pos a une zone rectangulaire ne contenant aucun individu vivant et pouvant contenir taille1 et taille2 places cote a cote
	#on introduit 4 entiers (un pour chaque bord du carre pos)
	crois = np.ones(4) #si crois[i] = 1, le bord i est autorise a croitre, sinon il ne bouge plus
	I,J = pos[0],pos[1]; N = Mental_Environment.N
	taille_tot = taille1+taille2; taille_max = max(taille1,taille2)
	while np.sum(crois)>0 :#tant qu'au moins un bord est encore autorise a croitre
		if crois[0]>0:
			if (Mental_Environment.carte_indiv[(I[0]-1)%N,J]<0).all():
				I = [(I[0]-1)%N] + I
			else:
				crois[0] = 0
		if crois[1]>0:
			if (Mental_Environment.carte_indiv[(I[-1]+1)%N,J]<0).all():
				I = I + [(I[-1]+1)%N]
			else:
				crois[1] = 0
		if crois[2]>0:
			if (Mental_Environment.carte_indiv[I,(J[0]-1)%N]<0).all():
				J = [(J[0]-1)%N] + J
			else:
				crois[2] = 0
		if crois[3]>0:
			if (Mental_Environment.carte_indiv[I,(J[-1]+1)%N]<0).all():
				J = J + [(J[-1]+1)%N]
			else:
				crois[3] = 0
		if len(I)>=taille_tot and len(J)>=taille_max:
			pos1 = [I[:taille1],J[:taille1]]
			pos2 = [I[len(I)-taille2:],J[len(J)-taille2:]]
			return pos1,pos2
		if len(I)>=taille_max and len(J)>=taille_tot:
			pos1 = [I[:taille1],J[:taille1]]
			pos2 = [I[len(I)-taille2:],J[len(J)-taille2:]]
			return pos1,pos2
	return [],[] #pas assez de place pour mener la division a son terme

def fct_senso_to_nutr(pos_info,N):
	#fonction de conversion infos sensorielles -> substances nutritives (renvoie un vecteur d'entiers de taille 3 si info_senso est un vecteur d'entiers)
	#cette fonction est non-lineaire
	#son resultat est de la forme (n,0,0) pour une info fournie par le sens interne
	#et de la forme (0,n,0) pour une info fournie par le sens externe
	#pos_info = endroit ou a ete trouvee l'info ; permet de determiner l'origine de l'info
	if pos_info[1]<N//2:
		#il s'agit d'une info fournie par le sens interne
		return np.asarray([10,0,0])
	else:
		#il s'agit d'une info fournie par le sens externe
		return np.asarray([0,10,0])
	return res

def amplitude(master_output):
	#renvoie l'amplitude du profil d'activation gaussien d'un indiv associe a la valeur master_output (entier naturel) du degre de maitrise du gene de sortie
	#l'amplitude est nulle si master_output = 0, et croit avec master_output
	return 3*master_output


class Esprit:
	def __init__(self,pos):
		#move_choice = choix du deplacement effectue par l'esprit dans le monde reel
		#self.move_choice = 0 -> deplacement vers la droite
		#self.move_choice = 1 -> deplacement vers le haut
		#self.move_choice = 2 -> deplacement vers la gauche
		#self.move_choice = 3 -> deplacement vers le bas
		#self.move_choice = 4 -> pas de deplacement
		self.move_choice = 4 #par defaut l'esprit reste immobile
		self.position = tuple(pos) #tuple de coordonnees entieres (i,j)
		self.info_senso = [4,0] #[k,n] ou k correspond au deplacement effectue et n = 1 si presence d'un objet, 0 sinon

	def move(self,N_real):
		#deplace l'esprit
		if self.move_choice<4:
			if self.move_choice%2==0:
				self.position = self.position[0],(self.position[1] + 1 - self.move_choice)%N_real
			else:
				self.position = (self.position[0] + self.move_choice - 2)%N_real,self.position[1]

	def get_info_senso(self,carte_objets):
		#carte_objets[i,j] = 1 si presence d'un objet, et 0 sinon
		self.info_senso = [self.move_choice,carte_objets[self.position]>0]

class Mental_Environment():
	def __init__(self,N):
		self.N = N #cote du terrain mental (lieu de vie de l'ecosysteme)
		self.carte_indiv = -np.ones((N,N),dtype=int) #case occupee par l'identifiant de l'individu present et -1 si pas d'individu
		#carte_senso[i,j] > 0 si une info sensorielle de mouvement ou de presence est enregistree en (i,j)
		#carte_senso[i,j] = 0 si aucune info sensorielle n'est enregistree en (i,j)
		self.carte_senso = np.zeros((N,N)) #au debut pas d'info senso
		#carte_bouffe[i,j,:] = liste des quantites des trois substances nutritives presentes sur la case (i,j)
		self.carte_bouffe = np.zeros((N,N,3)) #au debut aucune trace de substances organiques
		#l'etre simule est dote de 2 sens : un sens interne (perception du deplacement) et un sens externe (detecteur de presence)
		#position_input = emplacement des endroits ou les infos sensorielles sont injectees dans carte_senso
		#position_input[0] = position de l'input "deplacement vers la droite"
		#position_input[1] = position de l'input "deplacement vers le haut"
		#position_input[2] = position de l'input "deplacement vers la gauche"
		#position_input[3] = position de l'input "deplacement vers le bas"
		#position_input[4] = position de l'input "pas de deplacement"
		#position_input[5] = position de l'input "absence d'objet"
		#position_input[6] = position de l'input "presence d'un objet"
		self.position_input = [(N//10,N//4),(3*N//10,N//4),(5*N//10,N//4),(7*N//10,N//4),(9*N//10,N//4),(N//4,3*N//4),(3*N//4,3*N//4)]
		#position_output = emplacement des endroits ou les infos motrices sont collectees
		#position_output[0] = position de l'output "deplacement vers la droite"
		#position_output[1] = position de l'output "deplacement vers le haut"
		#position_output[2] = position de l'output "deplacement vers la gauche"
		#position_output[3] = position de l'output "deplacement vers le bas"
		#position_output[4] = position de l'output "pas de deplacement"
		self.position_output = self.position_input[:5]
		#output_value = liste des niveaux d'activation des output
		#output_value[k] = niveau d'activation du k-ieme output
		self.output_value = np.asarray([0,0,0,0,0]) #initialement tous les niveaux sont a zero
		#seuil_output = seuil d'activation d'un output
		#lorsque le niveau d'activation d'un output depasse ce seuil, il peut generer une info motrice
		#si l'output a genere une info motrice, son niveau d'activation retombe a zero
		self.seuil_output = 10
		self.modif_period = 10 #nombre de tours separant 2 attenuations de output_value

	def verif_output(self,Esprit):
		#regarde si une info senso peut etre generee
		Esprit.move_choice = find_case(self.output_value)

class Individu:
	def __init__(self,pos,panse,profil,num):
		self.profil = profil #profil genetique de l'indiv (vecteur)
		self.identifiant = num #numero identifiant l'individu de façon unique parmi les individus encore vivants
		self.taille = 1 + self.profil[12] #taille de l'indiv (taille >= 1)
		self.pref = tableau_pref[self.profil[13]]/100 #preferences nutritives de l'indiv (vecteur ligne de taille 3)
		self.tot_repas = self.taille**2 #quantite totale de substances nutritives mangees par indiv par tour
		self.mature = 1 + self.profil[11] #temps minimum au bout duquel un individu peut se reproduire
		self.age = 0 #nb de tours qu'a joue l'individu depuis sa naissance
		self.PA = 0 #pts d'action : vaut 1 si l'individu est autorise a agir et 0 sinon
		self.position = pos #cases occupées par l'individu sous forme de 2 listes d'entiers [I,J] (abscisses et ordonnees des cases occupees), len(I)=len(J)=self.taille
		self.stock_cap = stockage(self.profil[8:11],self.tot_repas) #capacite max de stockage de l'indiv des differents elements nutritifs
		self.panse = np.asarray(panse) #substances stockees dans la panse de l'indiv, sous la forme d'un vecteur ligne de 3 floats, panse[i] = quantité en élément i
		#l'individu mere repartit equitablement les substances de sa propre panse entre les indiv filles lors de la division cellulaire
		#matrice des rendements de conversion des substances nutr (determine par deg de maitrise dans genes de conv)
		mat_rendement = np.zeros((3,3))
		mat_rendement[0,1] = rendement(self.profil[2]) #rendement du gene de conv AB
		mat_rendement[0,2] = rendement(self.profil[3]) #rendement du gene de conv AC
		mat_rendement[1,0] = rendement(self.profil[4]) #rendement du gene de conv BA
		mat_rendement[1,2] = rendement(self.profil[5]) #rendement du gene de conv BC
		mat_rendement[2,0] = rendement(self.profil[6]) #rendement du gene de conv CA
		mat_rendement[2,1] = rendement(self.profil[7]) #rendement du gene de conv CB
		self.rendement = mat_rendement
		#liste des differentes facons de se nourrir
		self.dico_sustentation = {0:self.sustentation_pred,1:self.sustentation_necro}
		#mut_proba = liste des probas de mutation de chaque gene
		self.mut_proba = 0.2*np.ones(len(self.profil))
		self.mut_proba[13] = 0.1
		self.mut_proba[12] = 0.1

	def faim(self):
		#actualise le contenu de la panse de l'individu a cause de la faim
		self.panse-=self.tot_repas*self.pref

	def conversion(self,nourriture,pos_nourriture,Mental_Environment):
		#pos_nourriture = emplacement de la nourriture prelevee (une case)
		#applique les genes de conversion a nourriture (vecteur ligne de 3 entiers)
		#calcul des coefficients repartissant chaque substance entre genes de conversion
		coeff = np.zeros((3,3))
		for j in range(3):
			coeff[:,j] = self.tot_repas*self.pref[j]/(eps + self.panse[j])
		somme = np.sum(coeff,1)
		for i in range(3):
			coeff[:,i]/=somme
		transfo = coeff*self.rendement
		for i in range(3):
			transfo[i,i] = 1-(transfo[i,(i+1)%3] + transfo[i,(i-1)%3]) #normalisation des elements diagonaux pour conservation de la matiere
		self.panse += np.dot(nourriture,transfo)
		#surplus de nourriture apres repas
		surplus = self.panse - self.stock_cap
		info = (surplus>0)
		self.panse = self.stock_cap*info + (1-info)*self.panse #attention a ne pas depasser la limite de stockage
		Mental_Environment.carte_bouffe[pos_nourriture,:]=surplus*info #nourriture rejetee au sol par l'indiv (idee: l'indiv pourrait donner cette nourriture a un de ses compagnons)

	def conv_senso_to_nutr(self,pos_info,distance,Mental_Environment):
		#pos_info = emplacement de l'info sensorielle prelevee (une case)
		#applique la regle de conversion info sensorielle -> nourriture (info_senso = entier)
		#cette conversion est non-lineaire et se fait via une fonction externe fct_senso_to_nutr(info_senso)
		#la sensibilite de l'indiv a l'info sensorielle a un profil gaussien
		gain = fct_senso_to_nutr(pos_info,Mental_Environment.N)*self.profil[0]*exp(-distance/(2*self.taille**2))
		self.panse += gain
		#surplus de nourriture apres repas
		surplus = self.panse - self.stock_cap; info = (surplus>0)
		self.panse = self.stock_cap*info + (1-info)*self.panse #attention a ne pas depasser la limite de stockage
		Mental_Environment.carte_bouffe[pos_info,:]=surplus*info #nourriture rejetee au sol par l'indiv
		Mental_Environment.carte_senso[pos_info] = max(0,Mental_Environment.carte_senso[pos_info] - np.max(gain)/10) #on consomme une info sensorielle pour un gain de 10

	def mutation(self):
		#renvoie un duplicata mutant de self.profil
		#une mutation consiste en l'abaissement ou l'elevation d'une unite du deg de maitrise d'une capacite
		res=np.copy(self.profil)
		for i in range(len(self.profil)):
			if rd.random()<self.mut_proba[i]:
				if res[i]==0:
					res[i]+=1
				elif rd.random()<0.5:
					res[i]-=1
				else:
					res[i]+=1
		res[13] = res[13]%nb_pref
		return res

	def reproduction(self,population,Mental_Environment):
		#determination du profil genetique des entites filles
		profil1=self.mutation()
		profil2=self.mutation()
		taille1=profil1[12]+1
		taille2=profil2[12]+1
		#on attribue des parts de nourriture a chaque fille selon leurs besoins
		coeff = taille1**2/(taille1**2 + taille2**2)
		panse1 = self.panse*coeff
		panse2 = self.panse*(1-coeff)
		#on verifie qu'elles ont assez pour survivre au moins un tour
		if np.min(panse1-(taille1**2)*tableau_pref[profil1[13]]/100)<0 or np.min(panse2-(taille2**2)*tableau_pref[profil2[13]]/100)<0:
			return population
		#reproduction possible seulement si il y a de la place pour les deux entites filles
		pos1,pos2 = find_place(taille1,taille2,self.position,Mental_Environment)
		if len(pos1)==0: #pas assez de place
			return population
		#choix des identifiants des entites filles (population est triee par identifiants croissants)
		num1=population[-1].identifiant+1
		num2=num1+1
		#creation des 2 filles
		fille1=Individu(pos1,panse1,profil1,num1)
		fille2=Individu(pos2,panse2,profil2,num2)
		#on efface l'individu mere de la carte et de la population
		for k in self.position[0]:
			for l in self.position[1]:
				Mental_Environment.carte_indiv[k,l]=-1
		population.pop(find_indiv(population,self.identifiant))
		#on introduit les filles sur la carte et dans la population
		for i in pos1[0]:
			for j in pos1[1]:
				Mental_Environment.carte_indiv[i,j]=num1
		for i in pos2[0]:
			for j in pos2[1]:
				Mental_Environment.carte_indiv[i,j]=num2
		population+=[fille1,fille2] #population triee par identifiants croissants
		return population

	def sustentation_pred(self,population,Mental_Environment):
		#etape de nourrissage d'un indiv predateur
		#on commence par determiner la zone (carre) au sein de laquelle l'indiv va chercher sa proie
		I0 = self.position[0]; J0 = self.position[1]; N = Mental_Environment.N
		I = list((np.array(I0)-len(I0))%N)+I0+list((np.array(I0)+len(I0))%N)
		J = list((np.array(J0)-len(J0))%N)+J0+list((np.array(J0)+len(J0))%N)
		#on liste les proies potentielles
		liste_proie=[]
		for i in I:
			for j in J:
				num = Mental_Environment.carte_indiv[i,j]
				if num>-1:
					p = find_indiv(population,num)
					proie = population[p]
					if self.profil[14]>proie.profil[14]: #si l'indiv est un plus gros carnivore que sa proie, alors il peut tenter de la manger
						if self.taille>proie.taille-2: #si la proie est trop grosse, l'indiv ne peut la manger
							liste_proie+=[p]
		if len(liste_proie)>0:
			#l'indiv choisit la proie la plus grosse
			pmax = liste_proie[0]
			for p in liste_proie:
				if population[p].taille>population[pmax].taille:
					pmax = p
			proie = population[pmax]
			nourriture = proie.panse
			pos_nourriture = proie.position[0][proie.taille//2],proie.position[1][proie.taille//2]
			self.conversion(nourriture,pos_nourriture,Mental_Environment)
			#suppression de la proie mangee
			for k in proie.position[0]:
				for l in proie.position[1]:
					Mental_Environment.carte_indiv[k,l]=-1
			population.pop(pmax)
		return population,int(len(liste_proie)>0)

	def sustentation_necro(self,population,Mental_Environment):
		#nourrisage d'un indiv necrophage
		#on commence par determiner la zone (carre) dans laquelle l'indiv va chercher sa nourriture (il s'agit de celle repertoriee sur carte_bouffe)
		I0 = self.position[0]; J0 = self.position[1]; N = Mental_Environment.N
		I = list((np.array(I0)-len(I0))%N)+I0+list((np.array(I0)+len(I0))%N)
		J = list((np.array(J0)-len(J0))%N)+J0+list((np.array(J0)+len(J0))%N)
		#on liste les tas de bouffe aux alentours
		liste_cadavre=[]
		for i in I:
			for j in J:
				if np.sum(Mental_Environment.carte_bouffe[i,j,:])>0:
					liste_cadavre+=[(i,j)]
		if len(liste_cadavre)>0:
			#l'indiv choisit le tas repondant au mieux a ses besoins immediats
			#on determine l'element dont l'indiv a le plus besoin
			besoin_relatif = self.tot_repas*self.pref/(self.panse+eps)
			#imax = indice du maximum de besoin_relatif
			imax = 0
			for i in range(1,3):
				if besoin_relatif[i]>besoin_relatif[imax]:
					imax = i
			#choix du tas repondant au mieux a ses besoins immediats
			best_tas = liste_cadavre[0]
			for pos in liste_cadavre:
				if Mental_Environment.carte_bouffe[pos[0],pos[1],imax] > Mental_Environment.carte_bouffe[best_tas[0],best_tas[1],imax]:
					best_tas = pos
			nourriture = Mental_Environment.carte_bouffe[best_tas[0],best_tas[1],:]
			self.conversion(nourriture,best_tas,Mental_Environment)
		return population,0

	def deplacement(self,Mental_Environment):
		#etape de deplacement de l'indiv
		#on liste les directions de deplacement possibles
		liste_I = []; liste_J = []; N = Mental_Environment.N
		I,J = self.position[0],self.position[1]
		if (Mental_Environment.carte_indiv[(I[0]-1)%N,J]==-1).all():
			liste_I+=[[(i-1)%N for i in I]]; liste_J+=[J]
		if (Mental_Environment.carte_indiv[(I[-1]+1)%N,J]==-1).all():
			liste_I+=[[(i+1)%N for i in I]]; liste_J+=[J]
		if (Mental_Environment.carte_indiv[I,(J[0]-1)%N]==-1).all():
			liste_I+=[I]; liste_J+=[[(j-1)%N for j in J]]
		if (Mental_Environment.carte_indiv[I,(J[-1]+1)%N]==-1).all():
			liste_I+=[I]; liste_J+=[[(j+1)%N for j in J]]
		if len(liste_I)>0:
			#choix d'une direction de deplacement aleatoire
			choix = int(np.random.randint(0,len(liste_I),1))
			#on efface l'indiv de l'endroit ou il se trouve sur carte_indiv
			for i in I:
				for j in J:
					Mental_Environment.carte_indiv[i,j] = -1
			#deplacement d'une case dans la direction choisie
			self.position = [liste_I[choix],liste_J[choix]]
			#on iscrit le nouvel emplacement de l'indiv sur carte_indiv
			for i in self.position[0]:
				for j in self.position[1]:
					Mental_Environment.carte_indiv[i,j] = self.identifiant

	def action(self,population,Mental_Environment):
		#ce qu'il se passe au tour de jeu de l'individu :
		#on verifie si l'individu est mort de faim
		if np.min(self.panse)<0:
			for k in self.position[0]:
				for l in self.position[1]:
					Mental_Environment.carte_indiv[k,l]=-1
			Mental_Environment.carte_bouffe[self.position[0][self.taille//2],self.position[1][self.taille//2],:] += self.panse*(self.panse>0) #la nourriture restante est laissee sur place
			population.pop(find_indiv(population,self.identifiant))
			return population
		#l'indiv essaie de se nourrir : 2 sources de nourriture "actives" : individus vivants (predation), cadavres (carte_bouffe)
		choix = find_case([self.profil[14],self.profil[15]])
		population,proie = self.dico_sustentation[choix](population,Mental_Environment)
		#contribution de l'indiv a la conversion des infos sensorielles en substances nutritives
		#il s'agit d'une source de nourriture "passive"
		x_indiv,y_indiv = self.position[0][self.taille//2],self.position[1][self.taille//2] #centre de l'indiv
		for k in range(len(Mental_Environment.position_input)):
			pos_info = Mental_Environment.position_input[k][0],Mental_Environment.position_input[k][1]
			distance = (x_indiv - pos_info[0])**2 + (y_indiv - pos_info[1])**2 #distance au carre de l'indiv au k-ieme input
			self.conv_senso_to_nutr(pos_info,distance,Mental_Environment)
		#contribution de l'indiv a l'activation des output
		for k in range(len(Mental_Environment.position_output)):
			distance = (x_indiv - Mental_Environment.position_output[k][0])**2 + (y_indiv - Mental_Environment.position_output[k][1])**2 #distance au carre de l'indiv au k-ieme output
			Mental_Environment.output_value[k] += amplitude(self.profil[1])*exp(-distance/(2*self.taille**2)) #activation via un profil gaussien
		#l'indiv essaie de se deplacer
		for _ in range(self.profil[16]):
			self.deplacement(Mental_Environment)
		#l'indiv essaie de se reproduire (division cellulaire)
		if self.age>=self.mature:
			population=self.reproduction(population,Mental_Environment)
		#l'indiv subit des degats de faim
		self.faim()
		#l'indiv devient plus age d'un tour (il a reussi a survivre !)
		self.age += 1
		#mise de ses points d'action a zero
		self.PA = 0
		return population

def initialisation(N,N_real):
	#initialement, la population est réduite à 5 individus (nombre egal au nb d'inputs d'info senso) ne disposant d'aucune capacité spéciale, place au niveau
	#de chaque input d'infos senso
	#l'indiv originel est cependant capable de se nourrir par conversion d'infos sensorielles en elements organiques
	#il est aussi capable de stimuler les outputs
	profil_1 = np.zeros(17,dtype=int); profil_1[0] = 5; profil_1[1] = 5 #profil des indiv nes dans le secteur associe au sens interne
	profil_2 = np.copy(profil_1); profil_2[13] = 1 #profil des indiv nes dans le secteur associe au sens externe
	#la population est triee par identifiants croissants
	population = []; virtual_env = Mental_Environment(N)
	for k in range(5):
		I = [virtual_env.position_input[k][0]]; J = [virtual_env.position_input[k][1]]
		population += [Individu([I,J],[0.,0.,0.],profil_1,k+1)]
	for k in range(5,7):
		I = [virtual_env.position_input[k][0]]; J = [virtual_env.position_input[k][1]]
		population += [Individu([I,J],[0.,0.,0.],profil_2,k+1)]

	#enregistrement des individus sur la carte
	for indiv in population:
		for i in indiv.position[0]:
			for j in indiv.position[1]:
				virtual_env.carte_indiv[i,j]=indiv.identifiant
	#on place l'esprit au centre du monde (i.e. carte_objets)
	esprit = Esprit([N_real//2,N_real//2])
	return population,virtual_env,esprit

'''
#tests
test = np.random.randint(0,2,15)
print(test)
#print("new_test = ",test[[1,2]])
exit()
'''

#programme principal
def prog_main(duree,N,N_real):
	#duree = duree de la simulation
	#N_real = taille du monde reel ; N = taille du terrain virtuel
	#initialisation de carte_objets
	carte_objets = np.zeros((N_real,N_real),dtype=int)
#	carte_objets = np.ones((N_real,N_real),dtype=int)
	for i in range(N_real//2):
		carte_objets[2*i,:] = 1
	#initialisation de l'esprit, de la population virtuelle et du terrain virtuel
	population,virtual_env,esprit = initialisation(N,N_real)
	#lancement de la simulation (demarrage du temps)
	trajectoire = [(0,0)]*duree #trajectoire suivie par l'esprit au sein de carte_objets
	popsize = np.zeros(duree) #taille de la population virtuelle au cours du temps
	for t in range(duree):
		trajectoire[t] = esprit.position #on note la position de l'esprit pour analyse ulterieure
		popsize[t] = len(population)
		#l'esprit recolte de l'info sensorielle
		esprit.get_info_senso(carte_objets)
		#cette info est injectee dans l'environnement virtuel
		#info issue du sens externe
		virtual_env.carte_senso[virtual_env.position_input[esprit.info_senso[0]]] += 1
		#info issue du sens interne
		virtual_env.carte_senso[virtual_env.position_input[5 + esprit.info_senso[1]]] += 1
		#une fois l'info injectee, on fait jouer l'ecosysteme virtuel
		for indiv in population:
			indiv.PA = 1
		indice = 0; s = (len(population)>indice)
		while s==True:
			indiv = population[indice]
			population = indiv.action(population,virtual_env)
			new_indice = 0; size = len(population)
			while new_indice<size and population[new_indice].PA==0:
				new_indice += 1
			indice = new_indice
			s = (size>indice)
		#on genere une info motrice
		virtual_env.verif_output(esprit)
		esprit.move(N_real)
		if t%50==0:
			print("tps restant = ",duree-t)
	#affichage de la taille de la population virtuelle en fct du temps
	plt.figure()
	plt.xlabel("temps")
	plt.ylabel("observable")
	plt.plot(popsize,label="popsize")
	plt.legend()
	
	#affichage de la population virtuelle
	plt.figure()
	carte = np.asarray(virtual_env.carte_indiv>0,dtype=int)
	for pos in virtual_env.position_input:
		carte[pos] = 2
	for pos in virtual_env.position_output:
		carte[pos] = 3
	plt.imshow(carte)
	plt.colorbar()
	plt.title("distribution spatiale de la population virtuelle")

	#affichage de la trajectoire suivie par l'esprit ainsi que de carte_objets
	plt.figure()
	carte_traj = np.zeros(carte_objets.shape)
	for pos in trajectoire:
		carte_traj[pos] = 1
	plt.imshow(carte_traj)
	plt.title("trajectoire suivie par l'esprit")
	#coordonnees de l'esprit au cours du temps
	plt.figure()
	plt.xlabel("temps")
	plt.ylabel("coordonnee")
	plt.title("trajectoire suivie par l'esprit")
	plt.plot([pos[0] for pos in trajectoire],label="abscisse")
	plt.plot([pos[1] for pos in trajectoire],label="ordonnee")
	plt.legend()


N = 64 #taille du terrain virtuel
N_real = 100 #taille du terrain reel
duree = 1000 #duree de la simulation
prog_main(duree,N,N_real)
plt.show()
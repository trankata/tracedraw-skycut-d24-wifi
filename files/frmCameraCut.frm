VERSION 5.00
Begin VB.Form frmCameraCut
   Caption         =   "CameraCut D24"
   ClientHeight    =   7200
   ClientLeft      =   120
   ClientTop       =   465
   ClientWidth     =   7800
   Begin VB.TextBox txtKnife
      Height          =   285
      Left            =   2280
      TabIndex        =   1
      Top             =   240
      Width           =   1200
   End
   Begin VB.Label lblKnife
      Caption         =   "Blade offset (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   0
      Top             =   240
      Width           =   2000
   End
   Begin VB.TextBox txtOvercut
      Height          =   285
      Left            =   2280
      TabIndex        =   3
      Top             =   600
      Width           =   1200
   End
   Begin VB.Label lblOvercut
      Caption         =   "Overcut (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   2
      Top             =   600
      Width           =   2000
   End
   Begin VB.TextBox txtDist
      Height          =   285
      Left            =   2280
      TabIndex        =   5
      Top             =   960
      Width           =   1200
   End
   Begin VB.Label lblDist
      Caption         =   "Mark distance (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   4
      Top             =   960
      Width           =   2000
   End
   Begin VB.TextBox txtArm
      Height          =   285
      Left            =   2280
      TabIndex        =   7
      Top             =   1320
      Width           =   1200
   End
   Begin VB.Label lblArm
      Caption         =   "L arm (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   6
      Top             =   1320
      Width           =   2000
   End
   Begin VB.TextBox txtThick
      Height          =   285
      Left            =   2280
      TabIndex        =   9
      Top             =   1680
      Width           =   1200
   End
   Begin VB.Label lblThick
      Caption         =   "Line thickness (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   8
      Top             =   1680
      Width           =   2000
   End
   Begin VB.TextBox txtTri
      Height          =   285
      Left            =   2280
      TabIndex        =   11
      Top             =   2040
      Width           =   1200
   End
   Begin VB.Label lblTri
      Caption         =   "Triangle (mm)"
      Height          =   255
      Left            =   240
      TabIndex        =   10
      Top             =   2040
      Width           =   2000
   End
   Begin VB.TextBox txtHost
      Height          =   285
      Left            =   2280
      TabIndex        =   13
      Top             =   2520
      Width           =   2400
   End
   Begin VB.Label lblHost
      Caption         =   "D24 IP"
      Height          =   255
      Left            =   240
      TabIndex        =   12
      Top             =   2520
      Width           =   2000
   End
   Begin VB.TextBox txtPort
      Height          =   285
      Left            =   2280
      TabIndex        =   15
      Top             =   2880
      Width           =   1200
   End
   Begin VB.Label lblPort
      Caption         =   "Port"
      Height          =   255
      Left            =   240
      TabIndex        =   14
      Top             =   2880
      Width           =   2000
   End
   Begin VB.CommandButton cmdMarks
      Caption         =   "Add marks"
      Height          =   375
      Left            =   240
      TabIndex        =   19
      Top             =   5400
      Width           =   1800
   End
   Begin VB.CommandButton cmdRemove
      Caption         =   "Remove marks"
      Height          =   375
      Left            =   2280
      TabIndex        =   20
      Top             =   5400
      Width           =   1800
   End
   Begin VB.CommandButton cmdApply
      Caption         =   "Save settings"
      Height          =   375
      Left            =   240
      TabIndex        =   16
      Top             =   5880
      Width           =   1800
   End
   Begin VB.CommandButton cmdSend
      Caption         =   "Send D24"
      Height          =   375
      Left            =   2280
      TabIndex        =   17
      Top             =   5880
      Width           =   1800
   End
   Begin VB.CommandButton cmdClose
      Caption         =   "Close"
      Height          =   375
      Left            =   4320
      TabIndex        =   18
      Top             =   5880
      Width           =   1200
   End
   Begin VB.CommandButton cmdSettings
      Caption         =   "Settings"
      Height          =   375
      Left            =   240
      TabIndex        =   21
      Top             =   4440
      Width           =   1800
   End
   Begin VB.CommandButton cmdToCut
      Caption         =   "Move to Cut"
      Height          =   375
      Left            =   240
      TabIndex        =   25
      Top             =   4920
      Width           =   1800
   End
   Begin VB.CommandButton cmdCreateLayers
      Caption         =   "Create layers"
      Height          =   375
      Left            =   2280
      TabIndex        =   27
      Top             =   4920
      Width           =   1800
   End
   Begin VB.Label lblMode
      Caption         =   "Mode"
      Height          =   255
      Left            =   240
      TabIndex        =   22
      Top             =   3240
      Width           =   2000
   End
   Begin VB.Label lblHint
      Caption         =   "1) Select paths and press Move to Cut   2) Add marks   3) Send D24"
      Height          =   255
      Left            =   240
      TabIndex        =   26
      Top             =   6360
      Width           =   7200
   End
   Begin VB.CheckBox chkUseColors
      Caption         =   "Use per-colour settings"
      Height          =   300
      Left            =   240
      TabIndex        =   23
      Top             =   3600
      Width           =   3000
   End
   Begin VB.CheckBox chkMachineFS
      Caption         =   "Use machine force/speed"
      Height          =   300
      Left            =   240
      TabIndex        =   24
      Top             =   4020
      Width           =   3000
   End
End
Attribute VB_Name = "frmCameraCut"
Attribute VB_GlobalNameSpace = False
Attribute VB_Creatable = False
Attribute VB_PredeclaredId = True
Attribute VB_Exposed = False
Private Sub UserForm_Initialize()
Dim p$,h$,pt$,k$,o$,d$,ar$,th$,tr$
Dim bUC As Boolean, bUM As Boolean
p=Environ("HOME") & "/.config/cameracut/"
txtHost.Text="192.168.0.233":txtPort.Text="8080":txtKnife.Text="0.30":txtOvercut.Text="1.00"
Me.Caption="P0 black(crease),P1 other,red last(cut)"
Open p & "form.ini" For Input As #1
Input #1,h,pt,k,o,d,ar,th,tr
Close #1
txtHost.Text=h:txtPort.Text=pt:txtKnife.Text=k:txtOvercut.Text=o:txtDist.Text=d:txtArm.Text=ar:txtThick.Text=th:txtTri.Text=tr
ReadMode bUC, bUM
chkUseColors.Value=bUC
chkMachineFS.Value=bUM
If chkUseColors.Value=True And chkMachineFS.Value=True Then
    chkMachineFS.Value=False
    SaveMode True, False
End If
UpdateMode
End Sub

Private Sub cmdApply_Click()
    Dim p$:p=Environ("HOME") & "/.config/cameracut/"
    Open p & "form.ini" For Output As #1
    Write #1,txtHost.Text,txtPort.Text,txtKnife.Text,txtOvercut.Text,txtDist.Text,txtArm.Text,txtThick.Text,txtTri.Text
    Close #1
    SaveMode CBool(chkUseColors.Value), CBool(chkMachineFS.Value)
End Sub

Private Sub cmdSend_Click()
Dim name$,tmp$,home$:home=Environ("HOME")
With ActivePage.Layers.Item("Cut")
.Printable=True
name=home & "/.cut-out/queue/job-" & Format(Now,"yyyymmdd-hhnnss") & ".svg"
tmp=name & ".tmp.svg":ActiveDocument.Export tmp,"SVG":Name tmp As name
.Printable=False
End With
End Sub

Private Sub chkUseColors_Click()
    If chkUseColors.Value = True Then chkMachineFS.Value = False
    SaveMode CBool(chkUseColors.Value), CBool(chkMachineFS.Value)
    UpdateMode
End Sub

Private Sub chkMachineFS_Click()
    If chkMachineFS.Value = True Then chkUseColors.Value = False
    SaveMode CBool(chkUseColors.Value), CBool(chkMachineFS.Value)
    UpdateMode
End Sub

Private Sub UpdateMode()
    cmdSettings.Enabled = chkUseColors.Value
End Sub

Private Sub cmdMarks_Click()
AddCameraCutMarks CDbl(txtDist.Text), CDbl(txtArm.Text), CDbl(txtThick.Text), CDbl(txtTri.Text)
End Sub
Private Sub cmdRemove_Click()
RemoveCameraCutMarks
End Sub
Private Sub cmdClose_Click()
Unload Me
End Sub

Private Sub cmdSettings_Click()
    If chkUseColors.Value = True Then frmSettings.Show 0
End Sub

Private Sub cmdToCut_Click()
    MoveSelectionToCut
End Sub

Private Sub cmdCreateLayers_Click()
    CreateCameraCutLayers
End Sub
